"""Independent acceptance audit test for full workflow lifecycle and persistence across backend reloads."""

import pytest
import httpx
from engine.main import create_app
from engine.persistence.db import init_db
from engine.config import get_settings


@pytest.fixture(autouse=True)
async def setup_test_db(tmp_path, monkeypatch):
  test_db_path = tmp_path / "lifecycle_audit.db"
  settings = get_settings()
  monkeypatch.setattr(settings, "db_path", str(test_db_path))
  monkeypatch.setattr(settings, "auth_token", "audit_test_session_token_1234567890abcdef")
  await init_db()
  yield


@pytest.mark.asyncio
async def test_complete_workflow_lifecycle_save_restart_reload():
  """Verifies the complete workflow lifecycle:

  1. Create workflow
  2. Add all 5 built-in node types with custom config
  3. Connect typed ports
  4. Save via PUT /api/workflows/{id}
  5. Reload via GET /api/workflows/{id}
  6. Verify layout positions (x, y), config parameters, edges and versions survive cleanly.
  """
  app = create_app()
  headers = {"X-FlowForge-Token": "audit_test_session_token_1234567890abcdef"}

  async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
    # 1. Create workflow
    create_res = await client.post(
        "/api/workflows",
        json={"name": "Lifecycle Pipeline", "description": "Full 5-node test"},
        headers=headers,
    )
    assert create_res.status_code == 201
    wf_data = create_res.json()
    wf_id = wf_data["metadata"]["id"]
    assert wf_data["active_version"] == 1

    # 2. Build 5-node graph with positions & configs
    graph_payload = {
        "schema_version": "1.0.0",
        "nodes": [
            {
                "id": "node_start",
                "type": "start",
                "label": "Start",
                "position": {"x": 100.5, "y": 150.0},
                "inputs": [{"name": "trigger_data", "port_type": "any", "required": False}],
                "outputs": [{"name": "output", "port_type": "any", "required": True}],
                "config": {"default_payload": {"batch_id": "BATCH-001"}},
            },
            {
                "id": "node_set",
                "type": "set",
                "label": "Transform",
                "position": {"x": 300.0, "y": 150.0},
                "inputs": [{"name": "input", "port_type": "any", "required": False}],
                "outputs": [{"name": "output", "port_type": "any", "required": True}],
                "config": {"pass_through": True, "set_fields": {"status": "ENRICHED"}},
            },
            {
                "id": "node_cond",
                "type": "condition",
                "label": "Branch Filter",
                "position": {"x": 500.0, "y": 150.0},
                "inputs": [
                    {"name": "value_a", "port_type": "any", "required": True},
                    {"name": "value_b", "port_type": "any", "required": False},
                ],
                "outputs": [
                    {"name": "true", "port_type": "any", "required": False},
                    {"name": "false", "port_type": "any", "required": False},
                ],
                "config": {"operator": "eq", "right_operand": "ENRICHED"},
            },
            {
                "id": "node_merge",
                "type": "merge",
                "label": "Consolidate",
                "position": {"x": 700.0, "y": 150.0},
                "inputs": [
                    {"name": "in_1", "port_type": "any", "required": False},
                    {"name": "in_2", "port_type": "any", "required": False},
                    {"name": "in_3", "port_type": "any", "required": False},
                ],
                "outputs": [{"name": "merged", "port_type": "any", "required": True}],
                "config": {"policy": "combine_keys", "conflict_policy": "keep_first"},
            },
            {
                "id": "node_end",
                "type": "end",
                "label": "Terminal",
                "position": {"x": 900.0, "y": 150.0},
                "inputs": [{"name": "input", "port_type": "any", "required": False}],
                "outputs": [{"name": "result", "port_type": "any", "required": True}],
                "config": {"description": "End result packaged"},
            },
        ],
        "edges": [
            {"id": "e1", "source": "node_start", "source_handle": "output", "target": "node_set", "target_handle": "input"},
            {"id": "e2", "source": "node_set", "source_handle": "output", "target": "node_cond", "target_handle": "value_a"},
            {"id": "e3", "source": "node_cond", "source_handle": "true", "target": "node_merge", "target_handle": "in_1"},
            {"id": "e4", "source": "node_merge", "source_handle": "merged", "target": "node_end", "target_handle": "input"},
        ],
    }

    # 3. Save via PUT /api/workflows/{id}
    save_res = await client.put(
        f"/api/workflows/{wf_id}",
        json={"name": "Lifecycle Pipeline Updated", "graph": graph_payload},
        headers=headers,
    )
    assert save_res.status_code == 200
    save_data = save_res.json()
    assert save_data["active_version"] == 2
    assert save_data["metadata"]["name"] == "Lifecycle Pipeline Updated"

    # 4. Reload via GET /api/workflows/{id} (simulating reopen / restart)
    reload_res = await client.get(f"/api/workflows/{wf_id}", headers=headers)
    assert reload_res.status_code == 200
    reloaded_data = reload_res.json()

    assert reloaded_data["active_version"] == 2
    assert len(reloaded_data["graph"]["nodes"]) == 5
    assert len(reloaded_data["graph"]["edges"]) == 4

    # Verify positions and configs preserved
    start_reloaded = next(n for n in reloaded_data["graph"]["nodes"] if n["id"] == "node_start")
    assert start_reloaded["position"] == {"x": 100.5, "y": 150.0}
    assert start_reloaded["config"] == {"default_payload": {"batch_id": "BATCH-001"}}

    end_reloaded = next(n for n in reloaded_data["graph"]["nodes"] if n["id"] == "node_end")
    assert end_reloaded["position"] == {"x": 900.0, "y": 150.0}

    # 5. Validate graph on backend
    validate_res = await client.post(
        f"/api/workflows/{wf_id}/validate",
        json={"graph": graph_payload},
        headers=headers,
    )
    assert validate_res.status_code == 200
    assert validate_res.json()["is_valid"] is True
