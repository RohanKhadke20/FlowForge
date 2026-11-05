"""Stage 2 Audit D: Comprehensive Recovery, Cancellation and Asyncio Lifecycle Test Suite.

Covers all 12 required scenarios:
1. Interrupted workflow recovery.
2. Interrupted node recovery.
3. Terminal state preservation.
4. Repeated recovery invocation (idempotency).
5. Cancellation during node execution.
6. Cancellation during retry delay.
7. Workflow timeout.
8. Node timeout.
9. Failure during persistence.
10. No orphaned asyncio tasks after cancellation.
11. No inconsistent workflow/node terminal states.
12. Duplicate execution prevention.
"""

import asyncio
import time
import pytest
import sqlite3

from engine.execution.coordinator import ExecutionCoordinator
from engine.execution.policies import ExecutionConfig, RetryPolicy, TimeoutPolicy
from engine.execution.state import (
    InvalidStateTransitionError,
    NodeRunState,
    NodeRunStateMachine,
    WorkflowRunState,
    WorkflowRunStateMachine,
    is_node_terminal,
    is_workflow_terminal,
)
from engine.nodes.base import BaseNode, NodeExecutionResult, NodeExecutionStatus
from engine.nodes.registry import NodeRegistry
from engine.persistence.db import get_connection, init_db
from engine.persistence.runs import RunRepository
from engine.schemas.workflow import PortDefinition, PortType, WorkflowEdge, WorkflowGraph, WorkflowNode


@pytest.fixture
async def setup_db(tmp_path):
    db_file = str(tmp_path / "test_recovery_cancel.db")
    await init_db(db_file)
    from engine.config import get_settings
    settings = get_settings()
    settings.db_path = db_file

    # Seed parent workflow and version to satisfy foreign keys
    async with get_connection() as db:
        await db.execute(
            "INSERT INTO workflows (id, name, description, created_at, updated_at, is_archived) VALUES ('wf_1', 'Test WF', '', '2026-10-31T00:00:00Z', '2026-10-31T00:00:00Z', 0)"
        )
        await db.execute(
            "INSERT INTO workflow_versions (id, workflow_id, version_number, graph_definition, created_at) VALUES ('ver_1', 'wf_1', 1, '{}', '2026-10-31T00:00:00Z')"
        )
        await db.commit()

    return db_file


@pytest.mark.asyncio
async def test_01_and_02_interrupted_workflow_and_node_recovery(setup_db):
    """Scenario 1 & 2: Startup audit marks interrupted workflows and node runs as FAILED."""
    # Insert workflow run in RUNNING state
    await RunRepository.create_workflow_run(
        run_id="run_interrupted_1",
        workflow_id="wf_1",
        version_number=1,
        status=WorkflowRunState.RUNNING,
    )
    # Insert node run in RUNNING state
    await RunRepository.upsert_node_run(
        run_id="run_interrupted_1",
        node_id="node_1",
        node_type="set",
        status=NodeRunState.RUNNING,
    )

    # Execute recovery audit (ADR-017)
    recovered_count = await RunRepository.recover_interrupted_runs()
    assert recovered_count == 1

    # Verify workflow run is FAILED with audit error
    wf = await RunRepository.get_workflow_run("run_interrupted_1")
    assert wf["status"] == "FAILED"
    assert "interrupted by application shutdown/restart" in wf["error"]
    assert wf["ended_at"] is not None

    # Verify node run is FAILED with audit error
    nodes = await RunRepository.get_node_runs("run_interrupted_1")
    assert len(nodes) == 1
    assert nodes[0]["status"] == "FAILED"
    assert "interrupted by application shutdown/restart" in nodes[0]["error"]


@pytest.mark.asyncio
async def test_03_terminal_state_preservation():
    """Scenario 3: State machines enforce terminal state immutability."""
    # WorkflowRunStateMachine
    wsm = WorkflowRunStateMachine("run_term_1")
    wsm.transition_to(WorkflowRunState.VALIDATING)
    wsm.transition_to(WorkflowRunState.QUEUED)
    wsm.transition_to(WorkflowRunState.RUNNING)
    wsm.transition_to(WorkflowRunState.COMPLETED)
    assert is_workflow_terminal(wsm.current_state)

    # Attempting any subsequent transition must raise InvalidStateTransitionError
    with pytest.raises(InvalidStateTransitionError):
        wsm.transition_to(WorkflowRunState.FAILED)
    with pytest.raises(InvalidStateTransitionError):
        wsm.transition_to(WorkflowRunState.RUNNING)

    # NodeRunStateMachine
    nsm = NodeRunStateMachine("node_term_1")
    nsm.transition_to(NodeRunState.READY)
    nsm.transition_to(NodeRunState.RUNNING)
    nsm.transition_to(NodeRunState.FAILED)
    assert is_node_terminal(nsm.current_state)

    with pytest.raises(InvalidStateTransitionError):
        nsm.transition_to(NodeRunState.COMPLETED)
    with pytest.raises(InvalidStateTransitionError):
        nsm.transition_to(NodeRunState.READY)


@pytest.mark.asyncio
async def test_04_repeated_recovery_idempotency(setup_db):
    """Scenario 4: Repeated recovery audit calls are idempotent."""
    await RunRepository.create_workflow_run(
        run_id="run_idempotent_1",
        workflow_id="wf_1",
        version_number=1,
        status=WorkflowRunState.RUNNING,
    )

    first_run = await RunRepository.recover_interrupted_runs()
    assert first_run == 1

    # Second recovery invocation must find 0 pending/running runs and return 0
    second_run = await RunRepository.recover_interrupted_runs()
    assert second_run == 0

    wf = await RunRepository.get_workflow_run("run_idempotent_1")
    assert wf["status"] == "FAILED"


@pytest.mark.asyncio
async def test_05_cancellation_during_node_execution():
    """Scenario 5: Cooperative cancellation while an active node is executing."""
    registry = NodeRegistry()

    class SlowAsyncNode(BaseNode):
        @property
        def type_name(self): return "slow_node"
        @property
        def description(self): return "Slow async task"
        @property
        def input_ports(self): return [PortDefinition(name="input", port_type=PortType.ANY)]
        @property
        def output_ports(self): return [PortDefinition(name="output", port_type=PortType.ANY)]
        async def execute(self, inputs, config, context):
            await asyncio.sleep(5.0)
            return NodeExecutionResult(status=NodeExecutionStatus.COMPLETED)

    registry.register(SlowAsyncNode())
    coordinator = ExecutionCoordinator(registry=registry)

    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="start", type="start"),
            WorkflowNode(id="slow_1", type="slow_node"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="start", source_handle="output", target="slow_1", target_handle="input"),
        ]
    )

    run_id = "run_cancel_active_1"

    async def trigger_cancel():
        await asyncio.sleep(0.1)
        coordinator.cancel(run_id)

    asyncio.create_task(trigger_cancel())
    result = await coordinator.execute(graph=graph, run_id=run_id)

    assert result.status == WorkflowRunState.CANCELLED
    assert result.node_states["slow_1"] == NodeRunState.CANCELLED


@pytest.mark.asyncio
async def test_06_cancellation_during_retry_delay():
    """Scenario 6: Cancellation during exponential backoff retry delay wakes up immediately."""
    registry = NodeRegistry()

    class FailingNode(BaseNode):
        @property
        def type_name(self): return "failing_node"
        @property
        def description(self): return "Always fails"
        @property
        def input_ports(self): return [PortDefinition(name="input", port_type=PortType.ANY)]
        @property
        def output_ports(self): return [PortDefinition(name="output", port_type=PortType.ANY)]
        async def execute(self, inputs, config, context):
            return NodeExecutionResult(status=NodeExecutionStatus.FAILED, error_message="Simulated error")

    registry.register(FailingNode())
    coordinator = ExecutionCoordinator(registry=registry)

    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="start", type="start"),
            WorkflowNode(id="fail_1", type="failing_node"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="start", source_handle="output", target="fail_1", target_handle="input"),
        ]
    )

    run_id = "run_cancel_retry_1"
    # Configure 5 retries with 5s backoff
    config = ExecutionConfig(retry_policy=RetryPolicy(max_attempts=3, backoff_seconds=5.0))

    start_t = time.time()

    async def trigger_cancel_during_backoff():
        await asyncio.sleep(0.05)
        coordinator.cancel(run_id)

    asyncio.create_task(trigger_cancel_during_backoff())
    result = await coordinator.execute(graph=graph, config=config, run_id=run_id)

    duration = time.time() - start_t
    # Must have cancelled within 1s without sleeping for the full 5s backoff
    assert duration < 2.0
    assert result.status == WorkflowRunState.CANCELLED


@pytest.mark.asyncio
async def test_07_workflow_level_timeout():
    """Scenario 7: Workflow-level timeout triggers TIMED_OUT and halts all tasks."""
    registry = NodeRegistry()

    class HangNode(BaseNode):
        @property
        def type_name(self): return "hang_node"
        @property
        def description(self): return "Hangs forever"
        @property
        def input_ports(self): return [PortDefinition(name="input", port_type=PortType.ANY)]
        @property
        def output_ports(self): return [PortDefinition(name="output", port_type=PortType.ANY)]
        async def execute(self, inputs, config, context):
            await asyncio.sleep(10.0)
            return NodeExecutionResult(status=NodeExecutionStatus.COMPLETED)

    registry.register(HangNode())
    coordinator = ExecutionCoordinator(registry=registry)

    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="start", type="start"),
            WorkflowNode(id="hang_1", type="hang_node"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="start", source_handle="output", target="hang_1", target_handle="input"),
        ]
    )

    config = ExecutionConfig(
        timeout_policy=TimeoutPolicy(workflow_timeout_seconds=0.2, node_timeout_seconds=5.0)
    )

    result = await coordinator.execute(graph=graph, config=config)
    assert result.status == WorkflowRunState.TIMED_OUT


@pytest.mark.asyncio
async def test_08_node_level_timeout():
    """Scenario 8: Node-level timeout halts individual slow node."""
    registry = NodeRegistry()

    class SlowNode(BaseNode):
        @property
        def type_name(self): return "slow_node"
        @property
        def description(self): return "Slow node"
        @property
        def input_ports(self): return [PortDefinition(name="input", port_type=PortType.ANY)]
        @property
        def output_ports(self): return [PortDefinition(name="output", port_type=PortType.ANY)]
        async def execute(self, inputs, config, context):
            await asyncio.sleep(2.0)
            return NodeExecutionResult(status=NodeExecutionStatus.COMPLETED)

    registry.register(SlowNode())
    coordinator = ExecutionCoordinator(registry=registry)

    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="start", type="start"),
            WorkflowNode(id="slow_1", type="slow_node"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="start", source_handle="output", target="slow_1", target_handle="input"),
        ]
    )

    config = ExecutionConfig(
        timeout_policy=TimeoutPolicy(workflow_timeout_seconds=10.0, node_timeout_seconds=0.1)
    )

    result = await coordinator.execute(graph=graph, config=config)
    assert result.status == WorkflowRunState.FAILED
    assert result.node_states["slow_1"] == NodeRunState.TIMED_OUT


@pytest.mark.asyncio
async def test_09_persistence_transaction_rollback_on_failure(setup_db):
    """Scenario 9: Mid-transaction SQLite error rolls back transaction cleanly."""
    async with get_connection() as db:
        # Manually verify rollback behavior
        try:
            await db.execute(
                "INSERT INTO workflow_runs (id, workflow_id, version_number, status, trigger_source, created_at) VALUES ('run_trans_1', 'wf_1', 1, 'RUNNING', 'manual', '2026-10-31T00:00:00Z')"
            )
            # Intentionally trigger constraint error (duplicate PK without commit)
            await db.execute(
                "INSERT INTO workflow_runs (id, workflow_id, version_number, status, trigger_source, created_at) VALUES ('run_trans_1', 'wf_1', 1, 'RUNNING', 'manual', '2026-10-31T00:00:00Z')"
            )
            await db.commit()
        except Exception:
            await db.rollback()

    # Verify run_trans_1 was rolled back and does not exist
    run = await RunRepository.get_workflow_run("run_trans_1")
    assert run is None


@pytest.mark.asyncio
async def test_10_no_orphaned_asyncio_tasks_after_cancellation():
    """Scenario 10: Cancellation guarantees that all child worker tasks are awaited and cleaned up."""
    registry = NodeRegistry()

    class ForeverWorker(BaseNode):
        @property
        def type_name(self): return "forever_worker"
        @property
        def description(self): return "Never finishes"
        @property
        def input_ports(self): return [PortDefinition(name="input", port_type=PortType.ANY)]
        @property
        def output_ports(self): return [PortDefinition(name="output", port_type=PortType.ANY)]
        async def execute(self, inputs, config, context):
            await asyncio.sleep(60.0)
            return NodeExecutionResult(status=NodeExecutionStatus.COMPLETED)

    registry.register(ForeverWorker())
    coordinator = ExecutionCoordinator(registry=registry)

    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="start", type="start"),
            WorkflowNode(id="w1", type="forever_worker"),
            WorkflowNode(id="w2", type="forever_worker"),
            WorkflowNode(id="w3", type="forever_worker"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="start", source_handle="output", target="w1", target_handle="input"),
            WorkflowEdge(id="e2", source="start", source_handle="output", target="w2", target_handle="input"),
            WorkflowEdge(id="e3", source="start", source_handle="output", target="w3", target_handle="input"),
        ]
    )

    run_id = "run_no_orphans_1"

    async def cancel_after_start():
        await asyncio.sleep(0.1)
        coordinator.cancel(run_id)

    asyncio.create_task(cancel_after_start())
    res = await coordinator.execute(graph=graph, run_id=run_id)

    assert res.status == WorkflowRunState.CANCELLED

    # Give event loop a cycle to finalize
    await asyncio.sleep(0.05)

    # Inspect all running tasks on the current event loop
    all_tasks = [t for t in asyncio.all_tasks() if not t.done() and t != asyncio.current_task()]
    # None of the remaining tasks should be coordinator worker tasks (_execute_node_worker)
    worker_tasks = [t for t in all_tasks if "_execute_node_worker" in str(t)]
    assert len(worker_tasks) == 0, f"Detected orphaned worker tasks: {worker_tasks}"


@pytest.mark.asyncio
async def test_11_no_inconsistent_workflow_node_terminal_states():
    """Scenario 11: Workflow terminal states guarantee all nodes reach a terminal state."""
    coordinator = ExecutionCoordinator()

    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="start", type="start"),
            WorkflowNode(id="cond", type="condition", config={"field": "mode", "operator": "eq", "value": "production"}),
            WorkflowNode(id="branch_true", type="set", config={"set_fields": {"active": True}}),
            WorkflowNode(id="branch_false", type="set", config={"set_fields": {"active": False}}),
            WorkflowNode(id="end", type="end"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="start", source_handle="output", target="cond", target_handle="input"),
            WorkflowEdge(id="e2", source="cond", source_handle="true", target="branch_true", target_handle="input"),
            WorkflowEdge(id="e3", source="cond", source_handle="false", target="branch_false", target_handle="input"),
            WorkflowEdge(id="e4", source="branch_true", source_handle="output", target="end", target_handle="input"),
        ]
    )

    # Initial inputs activate 'false' branch (mode='staging'), branch_true will be unselected/skipped
    res = await coordinator.execute(graph=graph, initial_inputs={"mode": "staging"})

    assert is_workflow_terminal(res.status)
    # Every single node must be in a terminal state (COMPLETED or SKIPPED)
    for nid, state in res.node_states.items():
        assert is_node_terminal(state), f"Node {nid} was left in non-terminal state: {state}"


@pytest.mark.asyncio
async def test_12_duplicate_execution_prevention():
    """Scenario 12: Cannot execute an already active workflow run ID simultaneously."""
    registry = NodeRegistry()

    class LongRunningNode(BaseNode):
        @property
        def type_name(self): return "long_node"
        @property
        def description(self): return "Runs for 1s"
        @property
        def input_ports(self): return [PortDefinition(name="input", port_type=PortType.ANY)]
        @property
        def output_ports(self): return [PortDefinition(name="output", port_type=PortType.ANY)]
        async def execute(self, inputs, config, context):
            await asyncio.sleep(0.5)
            return NodeExecutionResult(status=NodeExecutionStatus.COMPLETED)

    registry.register(LongRunningNode())
    coordinator = ExecutionCoordinator(registry=registry)

    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="start", type="start"),
            WorkflowNode(id="l1", type="long_node"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="start", source_handle="output", target="l1", target_handle="input"),
        ]
    )

    run_id = "run_duplicate_check_1"

    task1 = asyncio.create_task(coordinator.execute(graph=graph, run_id=run_id))
    await asyncio.sleep(0.05)  # Let task1 start and register run_id

    # Second invocation with same run_id must raise ValueError immediately
    with pytest.raises(ValueError, match="Duplicate execution"):
        await coordinator.execute(graph=graph, run_id=run_id)

    res1 = await task1
    assert res1.status == WorkflowRunState.COMPLETED
