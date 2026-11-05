"""Integration Tests for Execution API Endpoints (ADR-016 Conformance)."""

import asyncio
import pytest
from httpx import AsyncClient, ASGITransport
from engine.config import get_settings
from engine.main import create_app
from engine.persistence.db import init_db


@pytest.mark.asyncio
async def test_execution_api_lifecycle(tmp_path):
    db_file = str(tmp_path / "test_runs_api.db")
    await init_db(db_file)

    token = "test-execution-secret-token"
    settings = get_settings()
    settings.auth_token = token
    settings.db_path = db_file

    app = create_app()
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Create a workflow with a valid DAG: Start -> Set -> End
        create_payload = {
            "name": "API Execution Pipeline",
            "description": "Integration test graph",
            "graph": {
                "schema_version": "1.0.0",
                "nodes": [
                    {"id": "n1", "type": "start"},
                    {"id": "n2", "type": "set", "config": {"set_fields": {"processed_by": "api_test"}}},
                    {"id": "n3", "type": "end"}
                ],
                "edges": [
                    {"id": "e1", "source": "n1", "source_handle": "output", "target": "n2", "target_handle": "input"},
                    {"id": "e2", "source": "n2", "source_handle": "output", "target": "n3", "target_handle": "input"}
                ]
            }
        }
        wf_res = await client.post(
            "/api/workflows",
            headers={"X-FlowForge-Token": token},
            json=create_payload
        )
        assert wf_res.status_code == 201
        workflow_id = wf_res.json()["metadata"]["id"]

        # 2. Test Validate Endpoint
        val_res = await client.post(
            f"/api/workflows/{workflow_id}/validate",
            headers={"X-FlowForge-Token": token}
        )
        assert val_res.status_code == 200
        val_data = val_res.json()
        assert val_data["is_valid"] is True
        assert val_data["topological_order"] == ["n1", "n2", "n3"]

        # 3. Security: Start run without token returns 401
        unauth_run = await client.post(
            f"/api/workflows/{workflow_id}/runs",
            json={"inputs": {"foo": "bar"}}
        )
        assert unauth_run.status_code == 401

        # 4. Start Run with valid token
        start_res = await client.post(
            f"/api/workflows/{workflow_id}/runs",
            headers={"X-FlowForge-Token": token},
            json={"inputs": {"batch_id": "BATCH-99"}, "max_concurrency": 2}
        )
        assert start_res.status_code == 201
        run_data = start_res.json()
        run_id = run_data["run_id"]
        assert run_id.startswith("run_")

        # 5. Wait briefly for background execution to complete
        await asyncio.sleep(0.5)

        # 6. Query Run Status
        status_res = await client.get(
            f"/api/runs/{run_id}",
            headers={"X-FlowForge-Token": token}
        )
        assert status_res.status_code == 200
        run_status = status_res.json()
        assert run_status["status"] == "COMPLETED"
        assert run_status["inputs"] == {"batch_id": "BATCH-99"}
        assert run_status["outputs"]["result"]["processed_by"] == "api_test"
        assert run_status["outputs"]["result"]["batch_id"] == "BATCH-99"

        # 7. Query Node Runs
        nodes_res = await client.get(
            f"/api/runs/{run_id}/nodes",
            headers={"X-FlowForge-Token": token}
        )
        assert nodes_res.status_code == 200
        nodes = nodes_res.json()
        assert len(nodes) == 3
        node_states = {n["node_id"]: n["status"] for n in nodes}
        assert node_states == {"n1": "COMPLETED", "n2": "COMPLETED", "n3": "COMPLETED"}

        # 8. Query Execution Events
        events_res = await client.get(
            f"/api/runs/{run_id}/events",
            headers={"X-FlowForge-Token": token}
        )
        assert events_res.status_code == 200
        events = events_res.json()
        assert len(events) >= 3
        event_types = [e["event_type"] for e in events]
        assert "RUN_CREATED" in event_types
        assert "RUN_STARTED" in event_types
        assert "RUN_COMPLETED" in event_types

        # 9. Query Workflow Run History
        history_res = await client.get(
            f"/api/workflows/{workflow_id}/runs",
            headers={"X-FlowForge-Token": token}
        )
        assert history_res.status_code == 200
        history = history_res.json()
        assert len(history) >= 1
        assert history[0]["id"] == run_id


@pytest.mark.asyncio
async def test_validation_endpoint_with_invalid_graph(tmp_path):
    db_file = str(tmp_path / "test_val_api.db")
    await init_db(db_file)

    token = "test-token"
    settings = get_settings()
    settings.auth_token = token
    settings.db_path = db_file

    app = create_app()
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Validate arbitrary graph with a cycle
        cyclical_graph = {
            "graph": {
                "schema_version": "1.0.0",
                "nodes": [
                    {"id": "a", "type": "start"},
                    {"id": "b", "type": "set"},
                ],
                "edges": [
                    {"id": "e1", "source": "a", "source_handle": "output", "target": "b", "target_handle": "input"},
                    {"id": "e2", "source": "b", "source_handle": "output", "target": "a", "target_handle": "trigger_data"},
                ]
            }
        }
        res = await client.post(
            "/api/workflows/dummy_wf/validate",
            headers={"X-FlowForge-Token": token},
            json=cyclical_graph
        )
        assert res.status_code == 200
        data = res.json()
        assert data["is_valid"] is False
        assert any(e["code"] == "CYCLE_DETECTED" for e in data["errors"])


@pytest.mark.asyncio
async def test_cancel_nonexistent_run_404(tmp_path):
    db_file = str(tmp_path / "test_cancel_api.db")
    await init_db(db_file)

    token = "test-token"
    settings = get_settings()
    settings.auth_token = token
    settings.db_path = db_file

    app = create_app()
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.post(
            "/api/runs/non_existent_run_id/cancel",
            headers={"X-FlowForge-Token": token}
        )
        assert res.status_code == 404
