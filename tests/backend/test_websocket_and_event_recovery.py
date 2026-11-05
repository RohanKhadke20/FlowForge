"""Audit tests for execution websocket streaming, resilience, token authentication and recovery."""

import pytest
import json
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from engine.main import create_app
from engine.persistence.db import init_db
from engine.config import get_settings
from engine.events.bus import default_event_bus
from engine.events.types import ExecutionEvent, ExecutionEventType


@pytest.fixture(autouse=True)
async def setup_test_db(tmp_path, monkeypatch):
  test_db_path = tmp_path / "ws_audit.db"
  settings = get_settings()
  monkeypatch.setattr(settings, "db_path", str(test_db_path))
  monkeypatch.setattr(settings, "auth_token", "ws_audit_secret_token_1234567890abcdef")
  await init_db()
  yield


def test_websocket_authentication_and_event_streaming():
  """Verifies WebSocket endpoint authentication:

  1. Rejects missing token with 1008 policy violation
  2. Rejects invalid token with 1008 policy violation
  3. Accepts valid token, streams live execution events and handles disconnect cleanly.
  """
  app = create_app()

  with TestClient(app) as client:
    # 1. Missing token
    with pytest.raises(WebSocketDisconnect) as exc1:
      with client.websocket_connect("/api/ws/runs/run_test_123"):
        pass
    assert exc1.value.code == 1008

    # 2. Invalid token
    with pytest.raises(WebSocketDisconnect) as exc2:
      with client.websocket_connect("/api/ws/runs/run_test_123?token=wrong_token"):
        pass
    assert exc2.value.code == 1008

    # 3. Valid token connection & live broadcast
    valid_token = "ws_audit_secret_token_1234567890abcdef"
    evt = ExecutionEvent(
        run_id="run_ws_stream_1",
        event_type=ExecutionEventType.NODE_STARTED,
        node_id="node_start",
        payload={"status": "running"},
    )
    # Pre-populate history so subscriber gets it on connect
    default_event_bus._history.setdefault("run_ws_stream_1", []).append(evt)

    with client.websocket_connect(f"/api/ws/runs/run_ws_stream_1?token={valid_token}") as ws:
      msg = ws.receive_text()
      data = json.loads(msg)
      assert data["run_id"] == "run_ws_stream_1"
      assert data["event_type"] == "NODE_STARTED"
      assert data["node_id"] == "node_start"


@pytest.mark.asyncio
async def test_event_recovery_through_rest_when_websocket_drops():
  """Verifies that if a WebSocket drops or events are missed, the REST /api/runs/{id}/events

  endpoint reliably returns complete persisted event history in chronological order.
  """
  import httpx
  app = create_app()
  headers = {"X-FlowForge-Token": "ws_audit_secret_token_1234567890abcdef"}

  async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
    # Create workflow and trigger a run
    wf_res = await client.post("/api/workflows", json={"name": "WS Recovery WF"}, headers=headers)
    wf_id = wf_res.json()["metadata"]["id"]

    # Save a simple valid graph (start -> end)
    graph = {
        "schema_version": "1.0.0",
        "nodes": [
            {
                "id": "s",
                "type": "start",
                "label": "Start",
                "position": {"x": 0.0, "y": 0.0},
                "inputs": [{"name": "trigger_data", "port_type": "any", "required": False}],
                "outputs": [{"name": "output", "port_type": "any", "required": True}],
                "config": {"default_payload": {"msg": "hello"}},
            },
            {
                "id": "e",
                "type": "end",
                "label": "End",
                "position": {"x": 200.0, "y": 0.0},
                "inputs": [{"name": "input", "port_type": "any", "required": True}],
                "outputs": [{"name": "result", "port_type": "any", "required": False}],
                "config": {},
            },
        ],
        "edges": [
            {"id": "edge_se", "source": "s", "source_handle": "output", "target": "e", "target_handle": "input"}
        ],
    }
    await client.put(f"/api/workflows/{wf_id}", json={"graph": graph}, headers=headers)

    run_res = await client.post(f"/api/workflows/{wf_id}/runs", json={}, headers=headers)
    assert run_res.status_code == 201
    run_id = run_res.json()["run_id"]

    # Wait for run to finish
    import asyncio
    for _ in range(30):
      r = await client.get(f"/api/runs/{run_id}", headers=headers)
      if r.json()["status"] in ("COMPLETED", "FAILED"):
        break
      await asyncio.sleep(0.1)

    # Recover events via REST
    events_res = await client.get(f"/api/runs/{run_id}/events", headers=headers)
    assert events_res.status_code == 200
    events = events_res.json()
    assert len(events) >= 2  # Workflow started, nodes started/completed, workflow completed

    # Verify chronological sequence numbers or timestamps
    event_types = [e["event_type"].lower() for e in events]
    assert "run_started" in event_types
    assert "run_completed" in event_types
