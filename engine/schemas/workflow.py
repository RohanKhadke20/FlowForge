"""FlowForge Versioned Workflow JSON Schema Specification."""

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


class PortType(str, Enum):
  STRING = "string"
  NUMBER = "number"
  BOOLEAN = "boolean"
  JSON_OBJECT = "json_object"
  JSON_ARRAY = "json_array"
  ANY = "any"


class PortDefinition(BaseModel):
  name: str = Field(..., description="Unique port identifier within the node")
  port_type: PortType = Field(default=PortType.ANY, description="Data type")
  description: Optional[str] = Field(
      default="", description="Port documentation"
  )
  required: bool = Field(
      default=True, description="Whether port must be connected"
  )
  default_value: Optional[Any] = Field(
      default=None, description="Default fallback constant"
  )


class NodePosition(BaseModel):
  x: float = Field(default=0.0, description="X coordinate on canvas")
  y: float = Field(default=0.0, description="Y coordinate on canvas")


class WorkflowNode(BaseModel):
  id: str = Field(..., description="Unique node identifier within the graph")
  type: str = Field(
      ..., description="Node handler type (e.g., manual_trigger, file_reader)"
  )
  label: str = Field(default="", description="User-friendly display label")
  position: NodePosition = Field(default_factory=NodePosition)
  inputs: List[PortDefinition] = Field(
      default_factory=list, description="Input ports"
  )
  outputs: List[PortDefinition] = Field(
      default_factory=list, description="Output ports"
  )
  config: Dict[str, Any] = Field(
      default_factory=dict, description="Node configuration parameters"
  )

  @field_validator("id")
  @classmethod
  def validate_id_not_empty(cls, v: str) -> str:
    if not v.strip():
      raise ValueError("Node id cannot be empty or whitespace")
    return v


class WorkflowEdge(BaseModel):
  id: str = Field(..., description="Unique edge identifier")
  source: str = Field(..., description="Source node ID")
  source_handle: str = Field(default="", description="Source output port name")
  target: str = Field(..., description="Target node ID")
  target_handle: str = Field(default="", description="Target input port name")

  @field_validator("id")
  @classmethod
  def validate_edge_id(cls, v: str) -> str:
    if not v.strip():
      raise ValueError("Edge id cannot be empty")
    return v


class WorkflowGraph(BaseModel):
  schema_version: str = Field(
      default="1.0.0", description="Semantic schema version"
  )
  nodes: List[WorkflowNode] = Field(
      default_factory=list, description="Graph nodes"
  )
  edges: List[WorkflowEdge] = Field(
      default_factory=list, description="Graph directed connections"
  )


class WorkflowMetadata(BaseModel):
  id: str = Field(..., description="UUID or unique slug for the workflow")
  name: str = Field(..., description="Workflow name")
  description: Optional[str] = Field(default="", description="Description")
  created_at: str = Field(
      default_factory=lambda: datetime.now(timezone.utc).isoformat()
  )
  updated_at: str = Field(
      default_factory=lambda: datetime.now(timezone.utc).isoformat()
  )
  is_archived: bool = Field(default=False)


class WorkflowCreate(BaseModel):
  name: str = Field(..., min_length=1, description="Workflow name")
  description: Optional[str] = Field(default="", description="Description")
  graph: Optional[WorkflowGraph] = Field(default_factory=WorkflowGraph)


class WorkflowUpdate(BaseModel):
  name: Optional[str] = None
  description: Optional[str] = None
  graph: Optional[WorkflowGraph] = None
  is_archived: Optional[bool] = None


class WorkflowResponse(BaseModel):
  metadata: WorkflowMetadata
  active_version: int = 1
  graph: WorkflowGraph
