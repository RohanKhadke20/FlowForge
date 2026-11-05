"""Unit Tests for DAG Validation, Kahn's Cycle Detection, and Topological Scheduling."""

import pytest
from engine.dag.validator import DAGValidator, DAGValidationError
from engine.schemas.workflow import WorkflowGraph, WorkflowNode, WorkflowEdge, PortDefinition, PortType


def test_valid_linear_dag():
    validator = DAGValidator()
    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="n1", type="start"),
            WorkflowNode(id="n2", type="set"),
            WorkflowNode(id="n3", type="end"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="n1", source_handle="output", target="n2", target_handle="input"),
            WorkflowEdge(id="e2", source="n2", source_handle="output", target="n3", target_handle="input"),
        ]
    )
    result = validator.validate(graph)
    assert result.is_valid is True
    assert result.errors == []
    assert result.topological_order == ["n1", "n2", "n3"]
    assert result.execution_levels == [["n1"], ["n2"], ["n3"]]


def test_valid_branching_and_merge_dag():
    validator = DAGValidator()
    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="start_node", type="start"),
            WorkflowNode(id="branch_a", type="set", config={"set_fields": {"branch": "A"}}),
            WorkflowNode(id="branch_b", type="set", config={"set_fields": {"branch": "B"}}),
            WorkflowNode(id="merge_node", type="merge", config={"policy": "combine_keys", "conflict_policy": "overwrite_with_last"}),
            WorkflowNode(id="end_node", type="end"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="start_node", source_handle="output", target="branch_a", target_handle="input"),
            WorkflowEdge(id="e2", source="start_node", source_handle="output", target="branch_b", target_handle="input"),
            WorkflowEdge(id="e3", source="branch_a", source_handle="output", target="merge_node", target_handle="in_1"),
            WorkflowEdge(id="e4", source="branch_b", source_handle="output", target="merge_node", target_handle="in_2"),
            WorkflowEdge(id="e5", source="merge_node", source_handle="merged", target="end_node", target_handle="input"),
        ]
    )
    result = validator.validate(graph)
    assert result.is_valid is True
    assert result.errors == []
    # Deterministic alphabetical tie-breaking: branch_a before branch_b
    assert result.execution_levels == [
        ["start_node"],
        ["branch_a", "branch_b"],
        ["merge_node"],
        ["end_node"]
    ]
    assert result.topological_order == ["start_node", "branch_a", "branch_b", "merge_node", "end_node"]


def test_deterministic_tie_breaking():
    """Verify that multiple parallel nodes with identical in-degree are ordered deterministically alphabetically."""
    validator = DAGValidator()
    # Create nodes out of alphabetical order
    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="start_1", type="start"),
            WorkflowNode(id="node_z", type="set"),
            WorkflowNode(id="node_m", type="set"),
            WorkflowNode(id="node_a", type="set"),
            WorkflowNode(id="end_1", type="end"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="start_1", source_handle="output", target="node_z", target_handle="input"),
            WorkflowEdge(id="e2", source="start_1", source_handle="output", target="node_m", target_handle="input"),
            WorkflowEdge(id="e3", source="start_1", source_handle="output", target="node_a", target_handle="input"),
            WorkflowEdge(id="e4", source="node_z", source_handle="output", target="end_1", target_handle="input"),
            WorkflowEdge(id="e5", source="node_m", source_handle="output", target="end_1", target_handle="input"),
            WorkflowEdge(id="e6", source="node_a", source_handle="output", target="end_1", target_handle="input"),
        ]
    )
    # Repeatedly validate and check that ordering is strictly node_a, node_m, node_z
    for _ in range(5):
        result = validator.validate(graph)
        assert result.is_valid is True
        assert result.execution_levels[1] == ["node_a", "node_m", "node_z"]


def test_cycle_detection():
    validator = DAGValidator()
    # n1 -> n2 -> n3 -> n1
    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="n1", type="start"),
            WorkflowNode(id="n2", type="set"),
            WorkflowNode(id="n3", type="set"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="n1", source_handle="output", target="n2", target_handle="input"),
            WorkflowEdge(id="e2", source="n2", source_handle="output", target="n3", target_handle="input"),
            WorkflowEdge(id="e3", source="n3", source_handle="output", target="n1", target_handle="trigger_data"),
        ]
    )
    result = validator.validate(graph)
    assert result.is_valid is False
    assert any(err.code == "CYCLE_DETECTED" for err in result.errors)


def test_self_loop_rejection():
    validator = DAGValidator()
    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="n1", type="start"),
            WorkflowNode(id="n2", type="set"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="n1", source_handle="output", target="n2", target_handle="input"),
            WorkflowEdge(id="e2", source="n2", source_handle="output", target="n2", target_handle="input"),
        ]
    )
    result = validator.validate(graph)
    assert result.is_valid is False
    assert any(err.code == "SELF_LOOP_DETECTED" for err in result.errors)


def test_missing_start_node_rejected():
    validator = DAGValidator()
    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="n1", type="set"),
            WorkflowNode(id="n2", type="end"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="n1", source_handle="output", target="n2", target_handle="input"),
        ]
    )
    result = validator.validate(graph)
    assert result.is_valid is False
    assert any(err.code == "MISSING_START_NODE" for err in result.errors)


def test_disconnected_node_rejected():
    validator = DAGValidator()
    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="n1", type="start"),
            WorkflowNode(id="n2", type="end"),
            WorkflowNode(id="n_orphan", type="set"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="n1", source_handle="output", target="n2", target_handle="input"),
        ]
    )
    result = validator.validate(graph)
    assert result.is_valid is False
    assert any(err.code == "DISCONNECTED_NODE" and err.node_id == "n_orphan" for err in result.errors)


def test_invalid_node_and_edge_references():
    validator = DAGValidator()
    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="n1", type="start"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="n1", source_handle="output", target="ghost_node", target_handle="input"),
        ]
    )
    result = validator.validate(graph)
    assert result.is_valid is False
    assert any(err.code == "INVALID_EDGE_TARGET" for err in result.errors)


def test_invalid_port_references():
    validator = DAGValidator()
    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="n1", type="start"),
            WorkflowNode(id="n2", type="end"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="n1", source_handle="non_existent_port", target="n2", target_handle="input"),
        ]
    )
    result = validator.validate(graph)
    assert result.is_valid is False
    assert any(err.code == "INVALID_OUTPUT_PORT" for err in result.errors)


def test_unknown_node_type_rejected():
    validator = DAGValidator()
    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="n1", type="start"),
            WorkflowNode(id="n2", type="malicious_custom_eval_node"),
        ],
        edges=[]
    )
    result = validator.validate(graph)
    assert result.is_valid is False
    assert any(err.code == "UNKNOWN_NODE_TYPE" for err in result.errors)
