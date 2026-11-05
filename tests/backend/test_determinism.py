"""Stage 2 Audit B: Determinism Verification Test Suite.

Proves and distinguishes:
A. Deterministic graph planning: Kahn's algorithm with alphabetical tie-breaking.
B. Deterministic execution scheduling: Eligibility evaluation order across runs.
C. Deterministic node outputs: Pure functional output generation.
D. Deterministic merge behavior: Stable port & source node ordering for collision resolution.
E. Non-deterministic classification of 'first_completed' merge policy.
"""

import asyncio
import copy
import random
import pytest

from engine.dag.validator import DAGValidator
from engine.execution.coordinator import ExecutionCoordinator
from engine.execution.policies import ExecutionConfig
from engine.nodes.builtin.merge import MergeNode
from engine.nodes.builtin.condition import ConditionNode
from engine.nodes.builtin.set_transform import SetTransformNode
from engine.schemas.workflow import WorkflowEdge, WorkflowGraph, WorkflowNode


def test_deterministic_graph_planning_kahn_tie_breaking():
    """Verify that Kahn's algorithm produces identical topological orders regardless of edge input list ordering."""
    validator = DAGValidator()

    # Create a graph with parallel branches: start -> (b, a, c) -> merge -> end
    base_edges = [
        WorkflowEdge(id="e1", source="start", source_handle="output", target="b", target_handle="input"),
        WorkflowEdge(id="e2", source="start", source_handle="output", target="a", target_handle="input"),
        WorkflowEdge(id="e3", source="start", source_handle="output", target="c", target_handle="input"),
        WorkflowEdge(id="e4", source="b", source_handle="output", target="merge", target_handle="in_1"),
        WorkflowEdge(id="e5", source="a", source_handle="output", target="merge", target_handle="in_2"),
        WorkflowEdge(id="e6", source="c", source_handle="output", target="merge", target_handle="in_3"),
        WorkflowEdge(id="e7", source="merge", source_handle="merged", target="end", target_handle="input"),
    ]

    nodes = [
        WorkflowNode(id="start", type="start"),
        WorkflowNode(id="b", type="set"),
        WorkflowNode(id="a", type="set"),
        WorkflowNode(id="c", type="set"),
        WorkflowNode(id="merge", type="merge"),
        WorkflowNode(id="end", type="end"),
    ]

    expected_order = None
    for seed in range(25):
        shuffled_edges = copy.deepcopy(base_edges)
        random.Random(seed).shuffle(shuffled_edges)

        graph = WorkflowGraph(nodes=nodes, edges=shuffled_edges)
        res = validator.validate(graph)
        assert res.is_valid

        # At the parallel stage, nodes 'a', 'b', 'c' must be ordered strictly alphabetically: a, b, c
        if expected_order is None:
            expected_order = res.topological_order
            assert expected_order == ["start", "a", "b", "c", "merge", "end"]
        else:
            assert res.topological_order == expected_order, f"Non-deterministic planning detected with seed {seed}"


@pytest.mark.asyncio
async def test_deterministic_merge_combine_keys_collision_policies():
    """Verify that collision policies 'keep_first' and 'overwrite_with_last' produce deterministic results."""
    merge_node = MergeNode()

    # Inputs across 3 ports with colliding key 'status'
    inputs = {
        "in_1": {"status": "from_in_1", "val_1": 10},
        "in_2": {"status": "from_in_2", "val_2": 20},
        "in_3": {"status": "from_in_3", "val_3": 30},
    }

    # 1. keep_first policy: must deterministically retain value from in_1 (first in sorted port order)
    res_keep = await merge_node.execute(
        inputs=inputs,
        config={"policy": "combine_keys", "conflict_policy": "keep_first"},
        context=None,
    )
    assert res_keep.status.value == "completed"
    assert res_keep.outputs["merged"]["status"] == "from_in_1"
    assert res_keep.outputs["merged"]["val_1"] == 10
    assert res_keep.outputs["merged"]["val_2"] == 20
    assert res_keep.outputs["merged"]["val_3"] == 30

    # 2. overwrite_with_last policy: must deterministically retain value from in_3 (last in sorted port order)
    res_overwrite = await merge_node.execute(
        inputs=inputs,
        config={"policy": "combine_keys", "conflict_policy": "overwrite_with_last"},
        context=None,
    )
    assert res_overwrite.status.value == "completed"
    assert res_overwrite.outputs["merged"]["status"] == "from_in_3"

    # 3. fail policy: must fail deterministically on conflict
    res_fail = await merge_node.execute(
        inputs=inputs,
        config={"policy": "combine_keys", "conflict_policy": "fail"},
        context=None,
    )
    assert res_fail.status.value == "failed"
    assert "Merge conflict detected" in res_fail.error_message


@pytest.mark.asyncio
async def test_deterministic_multi_edge_fan_in_ordering():
    """Verify that multiple edges connecting into the same handle produce a deterministically sorted input list."""
    coordinator = ExecutionCoordinator()

    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="start", type="start"),
            WorkflowNode(id="w_z", type="set", config={"set_fields": {"branch": "z"}}),
            WorkflowNode(id="w_a", type="set", config={"set_fields": {"branch": "a"}}),
            WorkflowNode(id="w_m", type="set", config={"set_fields": {"branch": "m"}}),
            WorkflowNode(id="merge", type="merge", config={"policy": "as_list"}),
            WorkflowNode(id="end", type="end"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="start", source_handle="output", target="w_z", target_handle="input"),
            WorkflowEdge(id="e2", source="start", source_handle="output", target="w_a", target_handle="input"),
            WorkflowEdge(id="e3", source="start", source_handle="output", target="w_m", target_handle="input"),
            # All 3 workers feed into 'in_1' handle of merge
            WorkflowEdge(id="e4", source="w_z", source_handle="output", target="merge", target_handle="in_1"),
            WorkflowEdge(id="e5", source="w_a", source_handle="output", target="merge", target_handle="in_1"),
            WorkflowEdge(id="e6", source="w_m", source_handle="output", target="merge", target_handle="in_1"),
            WorkflowEdge(id="e7", source="merge", source_handle="merged", target="end", target_handle="input"),
        ]
    )

    # Run 5 times: the resulting as_list order must be identical every time
    # Because edges are sorted by (target_handle, source_id, ...): w_a, w_m, w_z
    expected_branches = None
    for i in range(5):
        res = await coordinator.execute(graph=graph)
        assert res.status.value == "COMPLETED"
        merged_list = res.outputs.get("result", [])
        branches = [item["branch"] for item in merged_list if isinstance(item, dict) and "branch" in item]

        if expected_branches is None:
            expected_branches = branches
            assert expected_branches == ["a", "m", "z"]
        else:
            assert branches == expected_branches


@pytest.mark.asyncio
async def test_first_completed_merge_semantics_and_nondeterminism_classification():
    """Verify that 'first_completed' is explicitly classified as nondeterministic race-winner."""
    merge_node = MergeNode()

    class MockContext:
        def __init__(self):
            self.current_node_id = "merge_1"
            self.node_completion_order = ["branch_fast", "branch_slow"]
            self.node_outputs = {
                "branch_fast": {"winner": "fast"},
                "branch_slow": {"winner": "slow"},
            }

        def get_earliest_completed_source(self, node_id):
            return "branch_fast"

    inputs = {
        "in_1": {"winner": "slow"},
        "in_2": {"winner": "fast"},
    }

    res = await merge_node.execute(
        inputs=inputs,
        config={"policy": "first_completed"},
        context=MockContext(),
    )

    assert res.status.value == "completed"
    assert res.outputs["merged"] == {"winner": "fast"}
    assert res.execution_metadata["policy"] == "first_completed"
    assert res.execution_metadata["determinism"] == "nondeterministic_race_winner"
