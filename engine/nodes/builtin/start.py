"""Start Node — Deterministic Workflow Entry Point."""

from typing import Any, Dict, List
from engine.nodes.base import BaseNode, NodeExecutionResult, NodeExecutionStatus
from engine.schemas.workflow import PortDefinition, PortType


class StartNode(BaseNode):
  """Workflow entry point node. Produces the initial execution context."""

  @property
  def type_name(self) -> str:
    return "start"

  @property
  def description(self) -> str:
    return "Workflow entry point providing initial input data."

  @property
  def input_ports(self) -> List[PortDefinition]:
    return [
        PortDefinition(
            name="trigger_data",
            port_type=PortType.ANY,
            description="External trigger payload passed to workflow",
            required=False,
            default_value={},
        )
    ]

  @property
  def output_ports(self) -> List[PortDefinition]:
    return [
        PortDefinition(
            name="output",
            port_type=PortType.ANY,
            description="Initial workflow execution payload",
            required=True,
        )
    ]

  def validate_config(self, config: Dict[str, Any]) -> List[str]:
    errors = []
    default_payload = config.get("default_payload")
    if default_payload is not None and not isinstance(
        default_payload, (dict, list, str, int, float, bool)
    ):
      errors.append("Config 'default_payload' must be a valid JSON-serializable value")
    return errors

  async def execute(
      self, inputs: Dict[str, Any], config: Dict[str, Any], context: Any
  ) -> NodeExecutionResult:
    # Use trigger data if non-empty, fallback to config default_payload, or empty dict
    trigger = inputs.get("trigger_data")
    payload = trigger if trigger else config.get("default_payload", {})
    return NodeExecutionResult(
        status=NodeExecutionStatus.COMPLETED,
        outputs={"output": payload},
        execution_metadata={"source": "start_node"},
    )
