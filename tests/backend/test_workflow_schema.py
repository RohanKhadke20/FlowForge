"""Tests for Workflow JSON Schema Serialization, Deserialization and Validation."""

import json
import pytest
from pydantic import ValidationError
from engine.schemas.workflow import (
    WorkflowGraph,
    WorkflowNode,
    WorkflowEdge,
    NodePosition,
    PortDefinition,
    PortType,
    WorkflowCreate,
)

def test_workflow_serialization_and_deserialization():
    node1 = WorkflowNode(
        id="node_input",
        type="manual_trigger",
        label="Start Trigger",
        position=NodePosition(x=100.0, y=150.0),
        outputs=[PortDefinition(name="trigger", port_type=PortType.BOOLEAN)],
        config={"cron": "* * * * *"}
    )
    node2 = WorkflowNode(
        id="node_csv",
        type="file_reader",
        label="Read CSV",
        position=NodePosition(x=350.0, y=150.0),
        inputs=[PortDefinition(name="in", port_type=PortType.BOOLEAN)],
        outputs=[PortDefinition(name="rows", port_type=PortType.JSON_ARRAY)],
        config={"path": "data/records.csv"}
    )
    edge = WorkflowEdge(
        id="edge_1",
        source="node_input",
        source_handle="trigger",
        target="node_csv",
        target_handle="in"
    )

    graph = WorkflowGraph(
        schema_version="1.0.0",
        nodes=[node1, node2],
        edges=[edge]
    )

    # Serialize to JSON
    json_str = graph.model_dump_json()
    assert "manual_trigger" in json_str
    assert "records.csv" in json_str

    # Deserialize back
    parsed_graph = WorkflowGraph.model_validate_json(json_str)
    assert parsed_graph.schema_version == "1.0.0"
    assert len(parsed_graph.nodes) == 2
    assert len(parsed_graph.edges) == 1
    assert parsed_graph.nodes[0].id == "node_input"
    assert parsed_graph.nodes[1].config["path"] == "data/records.csv"

def test_invalid_node_id_rejected():
    with pytest.raises(ValidationError):
        WorkflowNode(
            id="   ", # Empty whitespace ID
            type="file_reader",
            position=NodePosition(x=0, y=0)
        )

def test_invalid_edge_id_rejected():
    with pytest.raises(ValidationError):
        WorkflowEdge(
            id="",
            source="n1",
            target="n2"
        )

def test_workflow_create_empty_name_rejected():
    with pytest.raises(ValidationError):
        WorkflowCreate(name="")
