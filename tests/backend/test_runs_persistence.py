"""Unit and Integration Tests for Run Persistence and Restart Recovery (ADR-017)."""

import pytest
from engine.execution.state import NodeRunState, WorkflowRunState
from engine.persistence.db import init_db, get_connection
from engine.persistence.runs import RunRepository


@pytest.mark.asyncio
async def test_run_persistence_crud_and_events(tmp_path):
    db_file = str(tmp_path / "test_runs_persistence.db")
    await init_db(db_file)

    async with get_connection() as db:
        # Create a parent workflow
        await db.execute(
            "INSERT INTO workflows (id, name, description, created_at, updated_at, is_archived) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            ("wf_test_runs", "Test Runs Pipeline", "", "2026-10-31T00:00:00Z", "2026-10-31T00:00:00Z", 0)
        )
        await db.execute(
            "INSERT INTO workflow_versions (id, workflow_id, version_number, graph_definition, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            ("ver_1", "wf_test_runs", 1, "{}", "2026-10-31T00:00:00Z")
        )
        await db.commit()

    # 1. Create a workflow run
    run = await RunRepository.create_workflow_run(
        run_id="run_101",
        workflow_id="wf_test_runs",
        version_number=1,
        status=WorkflowRunState.PENDING,
        trigger_source="manual",
        inputs={"param1": "val1"}
    )
    assert run["id"] == "run_101"
    assert run["status"] == "PENDING"

    # 2. Update workflow run to RUNNING then COMPLETED
    await RunRepository.update_workflow_run(
        run_id="run_101",
        status=WorkflowRunState.RUNNING,
        started_at="2026-10-31T12:00:00Z"
    )

    # Upsert node runs
    await RunRepository.upsert_node_run(
        run_id="run_101",
        node_id="start_node",
        node_type="start",
        status=NodeRunState.COMPLETED,
        outputs={"output": {"data": "ready"}}
    )

    await RunRepository.update_workflow_run(
        run_id="run_101",
        status=WorkflowRunState.COMPLETED,
        outputs={"final_result": "success"},
        ended_at="2026-10-31T12:00:05Z",
        duration_ms=5000.0
    )

    # 3. Read back run
    run_record = await RunRepository.get_workflow_run("run_101")
    assert run_record is not None
    assert run_record["status"] == "COMPLETED"
    assert run_record["inputs"] == {"param1": "val1"}
    assert run_record["outputs"] == {"final_result": "success"}
    assert run_record["duration_ms"] == 5000.0

    # 4. List workflow runs
    history = await RunRepository.list_workflow_runs("wf_test_runs")
    assert len(history) == 1
    assert history[0]["id"] == "run_101"

    # 5. Read back node runs
    node_runs = await RunRepository.get_node_runs("run_101")
    assert len(node_runs) == 1
    assert node_runs[0]["node_id"] == "start_node"
    assert node_runs[0]["status"] == "COMPLETED"

    # 6. Record and read events
    await RunRepository.record_event(
        run_id="run_101",
        event_type="NODE_STARTED",
        node_id="start_node",
        payload={"attempt": 1}
    )
    events = await RunRepository.get_run_events("run_101")
    assert len(events) >= 1
    assert events[0]["event_type"] == "NODE_STARTED"


@pytest.mark.asyncio
async def test_restart_recovery_of_interrupted_runs(tmp_path):
    """ADR-017: Interrupted runs left in non-terminal states are recovered to FAILED on startup."""
    db_file = str(tmp_path / "test_recovery.db")
    await init_db(db_file)

    async with get_connection() as db:
        await db.execute(
            "INSERT INTO workflows (id, name, created_at, updated_at) "
            "VALUES ('wf_rec', 'Recovery Test', '2026-10-31', '2026-10-31')"
        )
        await db.commit()

    # Simulate an active run that crashed/shut down unexpectedly while RUNNING
    await RunRepository.create_workflow_run(
        run_id="run_interrupted_1",
        workflow_id="wf_rec",
        version_number=1,
        status=WorkflowRunState.RUNNING
    )
    await RunRepository.upsert_node_run(
        run_id="run_interrupted_1",
        node_id="n_active",
        node_type="set",
        status=NodeRunState.RUNNING
    )

    # Simulate another run left in QUEUED
    await RunRepository.create_workflow_run(
        run_id="run_interrupted_2",
        workflow_id="wf_rec",
        version_number=1,
        status=WorkflowRunState.QUEUED
    )

    # Perform recovery
    recovered_count = await RunRepository.recover_interrupted_runs()
    assert recovered_count == 2

    # Verify both runs are now FAILED with recovery error
    rec1 = await RunRepository.get_workflow_run("run_interrupted_1")
    assert rec1["status"] == "FAILED"
    assert "interrupted by application shutdown/restart" in rec1["error"].lower()

    rec2 = await RunRepository.get_workflow_run("run_interrupted_2")
    assert rec2["status"] == "FAILED"

    # Verify node run is also FAILED
    node_runs = await RunRepository.get_node_runs("run_interrupted_1")
    assert node_runs[0]["status"] == "FAILED"

    # Verify audit event recorded
    events = await RunRepository.get_run_events("run_interrupted_1")
    assert any(e["event_type"] == "RUN_FAILED" and e["payload"].get("recovery") is True for e in events)
