"""Unit and Integration Tests for Asynchronous Execution Coordinator."""

import asyncio
import pytest
from engine.execution.coordinator import ExecutionCoordinator
from engine.execution.policies import ExecutionConfig, FailurePolicy, RetryPolicy, TimeoutPolicy
from engine.execution.state import WorkflowRunState, NodeRunState
from engine.schemas.workflow import WorkflowGraph, WorkflowNode, WorkflowEdge


@pytest.mark.asyncio
async def test_linear_workflow_execution():
    coordinator = ExecutionCoordinator()
    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="n_start", type="start"),
            WorkflowNode(id="n_transform", type="set", config={"set_fields": {"status": "processed", "code": 200}}),
            WorkflowNode(id="n_end", type="end"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="n_start", source_handle="output", target="n_transform", target_handle="input"),
            WorkflowEdge(id="e2", source="n_transform", source_handle="output", target="n_end", target_handle="input"),
        ]
    )

    result = await coordinator.execute(
        graph=graph,
        initial_inputs={"order_id": "ORD-12345"},
        config=ExecutionConfig(max_concurrency=2)
    )

    assert result.status == WorkflowRunState.COMPLETED
    assert result.error is None
    assert result.node_states["n_start"] == NodeRunState.COMPLETED
    assert result.node_states["n_transform"] == NodeRunState.COMPLETED
    assert result.node_states["n_end"] == NodeRunState.COMPLETED
    assert result.outputs["result"]["status"] == "processed"
    assert result.outputs["result"]["code"] == 200
    assert result.outputs["result"]["order_id"] == "ORD-12345"


@pytest.mark.asyncio
async def test_condition_branching_and_skipping():
    coordinator = ExecutionCoordinator()
    # Workflow: Start -> Condition (value_a == 10)
    #           true branch -> Set (branch: true_taken) -> End
    #           false branch -> Set (branch: false_taken) -> End
    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="start_node", type="start"),
            WorkflowNode(id="check_cond", type="condition", config={"operator": "eq", "value_b": 10}),
            WorkflowNode(id="true_action", type="set", config={"set_fields": {"path": "true_branch"}}),
            WorkflowNode(id="false_action", type="set", config={"set_fields": {"path": "false_branch"}}),
            WorkflowNode(id="merge_node", type="merge", config={"policy": "combine_keys", "conflict_policy": "overwrite_with_last"}),
            WorkflowNode(id="end_node", type="end"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="start_node", source_handle="output", target="check_cond", target_handle="value_a"),
            WorkflowEdge(id="e2", source="check_cond", source_handle="true", target="true_action", target_handle="input"),
            WorkflowEdge(id="e3", source="check_cond", source_handle="false", target="false_action", target_handle="input"),
            WorkflowEdge(id="e4", source="true_action", source_handle="output", target="merge_node", target_handle="in_1"),
            WorkflowEdge(id="e5", source="false_action", source_handle="output", target="merge_node", target_handle="in_2"),
            WorkflowEdge(id="e6", source="merge_node", source_handle="merged", target="end_node", target_handle="input"),
        ]
    )

    # Test 1: input 10 -> condition evaluates to TRUE
    res_true = await coordinator.execute(
        graph=graph,
        initial_inputs=10,
    )
    assert res_true.status == WorkflowRunState.COMPLETED
    assert res_true.node_states["check_cond"] == NodeRunState.COMPLETED
    assert res_true.node_states["true_action"] == NodeRunState.COMPLETED
    assert res_true.node_states["false_action"] == NodeRunState.SKIPPED
    assert res_true.outputs["result"]["path"] == "true_branch"

    # Test 2: input 99 -> condition evaluates to FALSE
    res_false = await coordinator.execute(
        graph=graph,
        initial_inputs=99,
    )
    assert res_false.status == WorkflowRunState.COMPLETED
    assert res_false.node_states["check_cond"] == NodeRunState.COMPLETED
    assert res_false.node_states["true_action"] == NodeRunState.SKIPPED
    assert res_false.node_states["false_action"] == NodeRunState.COMPLETED
    assert res_false.outputs["result"]["path"] == "false_branch"


@pytest.mark.asyncio
async def test_parallel_branches_and_merge():
    coordinator = ExecutionCoordinator()
    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="start_node", type="start"),
            WorkflowNode(id="worker_1", type="set", config={"set_fields": {"w1": "done"}}),
            WorkflowNode(id="worker_2", type="set", config={"set_fields": {"w2": "done"}}),
            WorkflowNode(id="worker_3", type="set", config={"set_fields": {"w3": "done"}}),
            WorkflowNode(id="merge_node", type="merge", config={"policy": "combine_keys", "conflict_policy": "overwrite_with_last"}),
            WorkflowNode(id="end_node", type="end"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="start_node", source_handle="output", target="worker_1", target_handle="input"),
            WorkflowEdge(id="e2", source="start_node", source_handle="output", target="worker_2", target_handle="input"),
            WorkflowEdge(id="e3", source="start_node", source_handle="output", target="worker_3", target_handle="input"),
            WorkflowEdge(id="e4", source="worker_1", source_handle="output", target="merge_node", target_handle="in_1"),
            WorkflowEdge(id="e5", source="worker_2", source_handle="output", target="merge_node", target_handle="in_2"),
            WorkflowEdge(id="e6", source="worker_3", source_handle="output", target="merge_node", target_handle="in_3"),
            WorkflowEdge(id="e7", source="merge_node", source_handle="merged", target="end_node", target_handle="input"),
        ]
    )

    result = await coordinator.execute(
        graph=graph,
        initial_inputs={"run_mode": "parallel"},
        config=ExecutionConfig(max_concurrency=4)
    )

    assert result.status == WorkflowRunState.COMPLETED
    assert result.node_states["worker_1"] == NodeRunState.COMPLETED
    assert result.node_states["worker_2"] == NodeRunState.COMPLETED
    assert result.node_states["worker_3"] == NodeRunState.COMPLETED
    assert result.outputs["result"] == {"run_mode": "parallel", "w1": "done", "w2": "done", "w3": "done"}


@pytest.mark.asyncio
async def test_failure_policy_fail_fast():
    coordinator = ExecutionCoordinator()
    # Create a merge node with deliberate conflict that triggers failure
    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="start_node", type="start"),
            WorkflowNode(id="b1", type="set", config={"set_fields": {"conflict_key": "val1"}}),
            WorkflowNode(id="b2", type="set", config={"set_fields": {"conflict_key": "val2"}}),
            WorkflowNode(id="merge_conflict", type="merge", config={"policy": "combine_keys", "conflict_policy": "fail"}),
            WorkflowNode(id="downstream_node", type="set", config={"set_fields": {"never": "runs"}}),
            WorkflowNode(id="end_node", type="end"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="start_node", source_handle="output", target="b1", target_handle="input"),
            WorkflowEdge(id="e2", source="start_node", source_handle="output", target="b2", target_handle="input"),
            WorkflowEdge(id="e3", source="b1", source_handle="output", target="merge_conflict", target_handle="in_1"),
            WorkflowEdge(id="e4", source="b2", source_handle="output", target="merge_conflict", target_handle="in_2"),
            WorkflowEdge(id="e5", source="merge_conflict", source_handle="merged", target="downstream_node", target_handle="input"),
            WorkflowEdge(id="e6", source="downstream_node", source_handle="output", target="end_node", target_handle="input"),
        ]
    )

    result = await coordinator.execute(
        graph=graph,
        config=ExecutionConfig(failure_policy=FailurePolicy.FAIL_FAST)
    )

    assert result.status == WorkflowRunState.FAILED
    assert result.node_states["merge_conflict"] == NodeRunState.FAILED
    # Downstream nodes must not be executed
    assert result.node_states["downstream_node"] in (NodeRunState.SKIPPED, NodeRunState.CANCELLED)
    assert result.node_states["end_node"] in (NodeRunState.SKIPPED, NodeRunState.CANCELLED)


@pytest.mark.asyncio
async def test_workflow_cancellation():
    coordinator = ExecutionCoordinator()

    # Define a custom slow node for testing cancellation
    from engine.nodes.base import BaseNode, NodeExecutionResult, NodeExecutionStatus
    from engine.schemas.workflow import PortDefinition, PortType
    from engine.nodes.registry import NodeRegistry

    class SlowMockNode(BaseNode):
        @property
        def type_name(self) -> str:
            return "slow_node"
        @property
        def description(self) -> str:
            return "Slow node for cancellation test"
        @property
        def input_ports(self):
            return [PortDefinition(name="input", port_type=PortType.ANY)]
        @property
        def output_ports(self):
            return [PortDefinition(name="output", port_type=PortType.ANY)]
        async def execute(self, inputs, config, context):
            await asyncio.sleep(2.0)
            return NodeExecutionResult(status=NodeExecutionStatus.COMPLETED, outputs={"output": "done"})

    custom_registry = NodeRegistry()
    custom_registry.register(SlowMockNode())
    custom_coordinator = ExecutionCoordinator(registry=custom_registry)

    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="n1", type="start"),
            WorkflowNode(id="n2", type="slow_node"),
            WorkflowNode(id="n3", type="end"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="n1", source_handle="output", target="n2", target_handle="input"),
            WorkflowEdge(id="e2", source="n2", source_handle="output", target="n3", target_handle="input"),
        ]
    )

    # Launch task and cancel after 0.2s
    task = asyncio.create_task(
        custom_coordinator.execute(
            graph=graph,
            config=ExecutionConfig(timeout_policy=TimeoutPolicy(workflow_timeout_seconds=5.0))
        )
    )
    await asyncio.sleep(0.2)
    # Cancel the running workflow task
    task.cancel()

    with pytest.raises(asyncio.CancelledError):
        await task

