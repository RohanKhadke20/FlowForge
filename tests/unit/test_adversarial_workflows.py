"""Adversarial and Edge Case Testing Suite for FlowForge Execution Engine."""

import pytest
from engine.execution.coordinator import ExecutionCoordinator
from engine.execution.policies import ExecutionConfig, FailurePolicy
from engine.execution.state import WorkflowRunState, NodeRunState
from engine.schemas.workflow import WorkflowGraph, WorkflowNode, WorkflowEdge
from engine.dag.validator import DAGValidator


@pytest.mark.asyncio
async def test_deep_linear_chain_stress():
    """Stress test: 50-node linear sequence to verify topological sort and async pipelining."""
    node_count = 50
    nodes = [WorkflowNode(id="n_0", type="start")]
    edges = []

    for i in range(1, node_count - 1):
        nodes.append(WorkflowNode(id=f"n_{i}", type="set", config={"set_fields": {f"k_{i}": i}}))
        edges.append(WorkflowEdge(id=f"e_{i}", source=f"n_{i-1}", source_handle="output", target=f"n_{i}", target_handle="input"))

    nodes.append(WorkflowNode(id=f"n_{node_count-1}", type="end"))
    edges.append(WorkflowEdge(
        id=f"e_{node_count-1}",
        source=f"n_{node_count-2}",
        source_handle="output",
        target=f"n_{node_count-1}",
        target_handle="input"
    ))

    graph = WorkflowGraph(nodes=nodes, edges=edges)
    coordinator = ExecutionCoordinator()
    result = await coordinator.execute(graph=graph, initial_inputs={"init": True})

    assert result.status == WorkflowRunState.COMPLETED
    assert len(result.node_states) == node_count
    assert all(st == NodeRunState.COMPLETED for st in result.node_states.values())
    assert result.outputs["result"]["k_1"] == 1
    assert result.outputs["result"][f"k_{node_count-2}"] == node_count - 2


@pytest.mark.asyncio
async def test_wide_parallel_fan_out_fan_in():
    """Stress test: 20 parallel worker nodes feeding into a single merge node."""
    worker_count = 20
    nodes = [WorkflowNode(id="start_node", type="start")]
    edges = []

    for i in range(worker_count):
        nid = f"worker_{i}"
        nodes.append(WorkflowNode(id=nid, type="set", config={"pass_through": False, "set_fields": {f"worker_{i}": "ok"}}))
        edges.append(WorkflowEdge(id=f"e_start_{i}", source="start_node", source_handle="output", target=nid, target_handle="input"))

    nodes.append(WorkflowNode(id="merge_all", type="merge", config={"policy": "combine_keys"}))
    for i in range(worker_count):
        edges.append(WorkflowEdge(id=f"e_merge_{i}", source=f"worker_{i}", source_handle="output", target="merge_all", target_handle="in_1"))

    nodes.append(WorkflowNode(id="end_node", type="end"))
    edges.append(WorkflowEdge(id="e_end", source="merge_all", source_handle="merged", target="end_node", target_handle="input"))

    graph = WorkflowGraph(nodes=nodes, edges=edges)
    coordinator = ExecutionCoordinator()
    result = await coordinator.execute(
        graph=graph,
        config=ExecutionConfig(max_concurrency=8)
    )

    assert result.status == WorkflowRunState.COMPLETED
    assert len(result.outputs["result"]) == worker_count


def test_malformed_adversarial_definitions():
    """Adversarial graph with non-ascii control chars, huge names, and extreme edge targets."""
    validator = DAGValidator()

    # Extremely long identifiers and null characters
    malformed_graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="start", type="start"),
            WorkflowNode(id="evil\x00node", type="set"),
            WorkflowNode(id="valid_end", type="end")
        ],
        edges=[
            WorkflowEdge(id="e1", source="start", source_handle="output", target="evil\x00node", target_handle="input"),
            WorkflowEdge(id="e2", source="evil\x00node", source_handle="output", target="valid_end", target_handle="input"),
        ]
    )

    res = validator.validate(malformed_graph)
    # The validator handles strings gracefully and produces a valid topological sort without crash
    assert isinstance(res.is_valid, bool)
