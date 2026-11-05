"""End Node — Deterministic Workflow Termination."""

from typing import Any, Dict, List
from engine.nodes.base import BaseNode, NodeExecutionResult, NodeExecutionStatus
from engine.schemas.workflow import PortDefinition, PortType


class EndNode(BaseNode):
  """Workflow terminal node. Marks successful completion and returns the final workflow outputs."""

  @property
  def type_name(self) -> str:
    return "end"

  @property
  def description(self) -> str:
    return "Workflow terminal node marking completion and capturing final output."

  @property
  def input_ports(self) -> List[PortDefinition]:
    return [
        PortDefinition(
            name="input",
            port_type=PortType.ANY,
            description="Final workflow output payload",
            required=False,
            default_value={},
        )
    ]

  @property
  def output_ports(self) -> List[PortDefinition]:
    return [
        PortDefinition(
            name="result",
            port_type=PortType.ANY,
            description="Final workflow execution result",
            required=True,
        )
    ]

  def validate_config(self, config: Dict[str, Any]) -> List[str]:
    return []

  async def execute(
      self, inputs: Dict[str, Any], config: Dict[str, Any], context: Any
  ) -> NodeExecutionResult:
    result_data = inputs.get("input", {})
    return NodeExecutionResult(
        status=NodeExecutionStatus.COMPLETED,
        outputs={"result": result_data},
        execution_metadata={"terminal": True},
    )
