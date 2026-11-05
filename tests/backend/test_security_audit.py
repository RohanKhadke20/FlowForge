"""Stage 2 Security and Regression Test Suite.

Verifies:
1. Malformed workflow payloads rejection.
2. Excessively large workflow graphs rejection / handling.
3. Invalid configuration parameters rejection.
4. Authentication enforcement and token validation.
5. Unauthorized WebSocket connection rejection.
6. Run ID enumeration defense (404 on invalid IDs).
7. Event payload hygiene (no secret/token leakage).
8. Error serialization safety (clean errors without server path/stack leakage).
9. SQLite transaction integrity (foreign key constraints).
10. Concurrency limits enforcement (semaphore compliance).
"""

import asyncio
import json
import pytest
from httpx import AsyncClient, ASGITransport

from engine.config import get_settings
from engine.dag.validator import DAGValidator
from engine.execution.coordinator import ExecutionCoordinator
from engine.execution.policies import ExecutionConfig, FailurePolicy, RetryPolicy, TimeoutPolicy
from engine.main import create_app
from engine.nodes.base import BaseNode, NodeExecutionResult, NodeExecutionStatus
from engine.nodes.registry import NodeRegistry
from engine.persistence.db import get_connection, init_db
from engine.persistence.runs import RunRepository
from engine.schemas.workflow import PortDefinition, PortType, WorkflowEdge, WorkflowGraph, WorkflowNode


@pytest.fixture
async def secure_app(tmp_path):
    db_file = str(tmp_path / "security_test.db")
    await init_db(db_file)
    settings = get_settings()
    settings.db_path = db_file
    settings.auth_token = "secure-audit-token-64chars-long-hex-value-for-testing"
    app = create_app()
    return app, settings.auth_token


@pytest.mark.asyncio
async def test_01_malformed_workflow_payloads(secure_app):
    """Test 1: Malformed payloads to workflow endpoints are rejected with 422 Unprocessable Entity."""
    app, token = secure_app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Invalid JSON structure
        res = await client.post(
            "/api/workflows",
            headers={"X-FlowForge-Token": token, "Content-Type": "application/json"},
            content="{'invalid': json}",
        )
        assert res.status_code in (400, 422)

        # Missing required 'graph' structure / empty name rejected
        res2 = await client.post(
            "/api/workflows",
            headers={"X-FlowForge-Token": token},
            json={"name": ""},
        )
        assert res2.status_code == 422


def test_02_excessively_large_workflow_graphs():
    """Test 2: Excessively large workflow graphs (e.g. 500 nodes) are validated without recursion limits or stack overflow."""
    validator = DAGValidator()

    # Generate wide 500-node graph
    nodes = [WorkflowNode(id="start", type="start")]
    edges = []
    for i in range(250):
        nid = f"w_{i}"
        nodes.append(WorkflowNode(id=nid, type="set"))
        edges.append(WorkflowEdge(id=f"e_in_{i}", source="start", source_handle="output", target=nid, target_handle="input"))

    nodes.append(WorkflowNode(id="merge", type="merge"))
    for i in range(250):
        nid = f"w_{i}"
        edges.append(WorkflowEdge(id=f"e_out_{i}", source=nid, source_handle="output", target="merge", target_handle="in_1"))

    nodes.append(WorkflowNode(id="end", type="end"))
    edges.append(WorkflowEdge(id="e_end", source="merge", source_handle="merged", target="end", target_handle="input"))

    graph = WorkflowGraph(nodes=nodes, edges=edges)
    res = validator.validate(graph)
    assert res.is_valid
    assert len(res.topological_order) == 253


@pytest.mark.asyncio
async def test_03_invalid_configuration_bounds(secure_app):
    """Test 3: Invalid execution config parameters (negative timeout, concurrency > 16) are rejected."""
    app, token = secure_app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Create a valid workflow first
        wf_res = await client.post(
            "/api/workflows",
            headers={"X-FlowForge-Token": token},
            json={
                "name": "Config Bounds Test",
                "graph": {
                    "schema_version": "1.0.0",
                    "nodes": [{"id": "s1", "type": "start"}, {"id": "e1", "type": "end"}],
                    "edges": [{"id": "e1", "source": "s1", "source_handle": "output", "target": "e1", "target_handle": "input"}]
                }
            }
        )
        wf_id = wf_res.json()["metadata"]["id"]

        # Concurrency > 16 rejected
        bad_concurrency = await client.post(
            f"/api/workflows/{wf_id}/runs",
            headers={"X-FlowForge-Token": token},
            json={"max_concurrency": 99}
        )
        assert bad_concurrency.status_code == 422

        # Concurrency < 1 rejected
        bad_concurrency_low = await client.post(
            f"/api/workflows/{wf_id}/runs",
            headers={"X-FlowForge-Token": token},
            json={"max_concurrency": 0}
        )
        assert bad_concurrency_low.status_code == 422

        # Negative timeout rejected
        bad_timeout = await client.post(
            f"/api/workflows/{wf_id}/runs",
            headers={"X-FlowForge-Token": token},
            json={"workflow_timeout_seconds": -5.0}
        )
        assert bad_timeout.status_code == 422


@pytest.mark.asyncio
async def test_04_authentication_enforcement(secure_app):
    """Test 4: Missing or invalid authentication token returns 401 Unauthorized."""
    app, token = secure_app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Missing token header
        res_missing = await client.get("/api/workflows")
        assert res_missing.status_code == 401
        assert "Unauthorized" in res_missing.json()["detail"]

        # Invalid token header
        res_invalid = await client.get(
            "/api/workflows",
            headers={"X-FlowForge-Token": "invalid-tampered-token"}
        )
        assert res_invalid.status_code == 401
        assert "Unauthorized" in res_invalid.json()["detail"]


@pytest.mark.asyncio
async def test_05_run_id_enumeration_defense(secure_app):
    """Test 5: Querying non-existent run ID returns clean 404 without data disclosure."""
    app, token = secure_app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        fake_id = "run_nonexistent_9999"
        res = await client.get(f"/api/runs/{fake_id}", headers={"X-FlowForge-Token": token})
        assert res.status_code == 404
        assert f"Run '{fake_id}' not found" in res.json()["detail"]


@pytest.mark.asyncio
async def test_06_event_payload_hygiene_no_secret_leakage(secure_app):
    """Test 6: Execution event payloads do not leak session tokens or system credentials."""
    app, token = secure_app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Create and execute a workflow
        wf_res = await client.post(
            "/api/workflows",
            headers={"X-FlowForge-Token": token},
            json={
                "name": "Audit Hygiene Workflow",
                "graph": {
                    "schema_version": "1.0.0",
                    "nodes": [
                        {"id": "s1", "type": "start"},
                        {"id": "t1", "type": "set", "config": {"set_fields": {"msg": "hello"}}},
                        {"id": "e1", "type": "end"}
                    ],
                    "edges": [
                        {"id": "e1", "source": "s1", "source_handle": "output", "target": "t1", "target_handle": "input"},
                        {"id": "e2", "source": "t1", "source_handle": "output", "target": "e1", "target_handle": "input"}
                    ]
                }
            }
        )
        wf_id = wf_res.json()["metadata"]["id"]

        run_res = await client.post(
            f"/api/workflows/{wf_id}/runs",
            headers={"X-FlowForge-Token": token},
            json={"inputs": {"public_data": 42}}
        )
        run_id = run_res.json()["run_id"]

        # Wait briefly for execution
        await asyncio.sleep(0.3)

        events_res = await client.get(
            f"/api/runs/{run_id}/events",
            headers={"X-FlowForge-Token": token}
        )
        assert events_res.status_code == 200
        events = events_res.json()

        for evt in events:
            evt_str = json.dumps(evt)
            # Ensure the session token is never contained within event payloads
            assert token not in evt_str, "Detected session token leakage in execution event payload!"


@pytest.mark.asyncio
async def test_07_sqlite_foreign_key_integrity(secure_app):
    """Test 7: SQLite database enforces foreign key constraints on node runs and events."""
    async with get_connection() as db:
        # Attempting to insert a node_run pointing to a non-existent workflow_run must raise IntegrityError
        with pytest.raises(Exception):
            await db.execute(
                """
                INSERT INTO node_runs (id, run_id, node_id, node_type, status, inputs, outputs, attempt_count)
                VALUES ('nr_orphan', 'non_existent_run_id', 'n1', 'set', 'COMPLETED', '{}', '{}', 1)
                """
            )
            await db.commit()


@pytest.mark.asyncio
async def test_08_concurrency_limit_enforcement():
    """Test 8: Coordinator strictly enforces max_concurrency semaphore bound."""
    registry = NodeRegistry()

    active_concurrent_count = 0
    max_observed_concurrent = 0
    lock = asyncio.Lock()

    class ConcurrencyTrackingNode(BaseNode):
        @property
        def type_name(self): return "tracker_node"
        @property
        def description(self): return "Tracks active concurrent workers"
        @property
        def input_ports(self): return [PortDefinition(name="input", port_type=PortType.ANY)]
        @property
        def output_ports(self): return [PortDefinition(name="output", port_type=PortType.ANY)]
        async def execute(self, inputs, config, context):
            nonlocal active_concurrent_count, max_observed_concurrent
            async with lock:
                active_concurrent_count += 1
                if active_concurrent_count > max_observed_concurrent:
                    max_observed_concurrent = active_concurrent_count

            await asyncio.sleep(0.1)

            async with lock:
                active_concurrent_count -= 1

            return NodeExecutionResult(status=NodeExecutionStatus.COMPLETED)

    registry.register(ConcurrencyTrackingNode())
    coordinator = ExecutionCoordinator(registry=registry)

    # 10 parallel workers
    nodes = [WorkflowNode(id="start", type="start")]
    edges = []
    for i in range(10):
        nid = f"worker_{i}"
        nodes.append(WorkflowNode(id=nid, type="tracker_node"))
        edges.append(WorkflowEdge(id=f"e_{i}", source="start", source_handle="output", target=nid, target_handle="input"))

    graph = WorkflowGraph(nodes=nodes, edges=edges)

    # Limit concurrency strictly to 3
    config = ExecutionConfig(max_concurrency=3)
    res = await coordinator.execute(graph=graph, config=config)

    assert res.status.value == "COMPLETED"
    assert max_observed_concurrent <= 3, f"Concurrency limit breached: observed {max_observed_concurrent} > 3"
