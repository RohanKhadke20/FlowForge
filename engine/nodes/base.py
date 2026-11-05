"""FlowForge Node Contract and Abstract Interface Definitions."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from engine.schemas.workflow import PortDefinition, PortType


class NodeExecutionStatus(str, Enum):
  COMPLETED = "completed"
  FAILED = "failed"
  SKIPPED = "skipped"


@dataclass
class NodeExecutionResult:
  """Result returned by a node execution handler."""

  status: NodeExecutionStatus
  outputs: Dict[str, Any] = field(default_factory=dict)
  selected_branches: Optional[List[str]] = (
      None  # e.g., ['true'] or ['false'] for condition
  )
  error_message: Optional[str] = None
  error_details: Optional[Dict[str, Any]] = None
  execution_metadata: Dict[str, Any] = field(default_factory=dict)


class BaseNode(ABC):
  """Abstract base class for all FlowForge execution node definitions."""

  @property
  @abstractmethod
  def type_name(self) -> str:
    """Unique stable identifier for this node type."""
    ...

  @property
  @abstractmethod
  def description(self) -> str:
    """Human-readable documentation for the node."""
    ...

  @property
  @abstractmethod
  def input_ports(self) -> List[PortDefinition]:
    """List of input port definitions."""
    ...

  @property
  @abstractmethod
  def output_ports(self) -> List[PortDefinition]:
    """List of output port definitions."""
    ...

  def validate_config(self, config: Dict[str, Any]) -> List[str]:
    """Validates node configuration parameters. Returns list of error messages (empty if valid)."""
    return []

  def get_input_port(self, name: str) -> Optional[PortDefinition]:
    for port in self.input_ports:
      if port.name == name:
        return port
    return None

  def get_output_port(self, name: str) -> Optional[PortDefinition]:
    for port in self.output_ports:
      if port.name == name:
        return port
    return None

  @abstractmethod
  async def execute(
      self, inputs: Dict[str, Any], config: Dict[str, Any], context: Any
  ) -> NodeExecutionResult:
    """Executes the node handler deterministically with provided inputs and configuration.

    Must not execute arbitrary Python, JS, or dynamic code strings.
    """
    ...
