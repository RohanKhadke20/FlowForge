"""Condition Node — Deterministic Branch Evaluation."""

from typing import Any, Dict, List
from engine.nodes.base import BaseNode, NodeExecutionResult, NodeExecutionStatus
from engine.schemas.workflow import PortDefinition, PortType

SUPPORTED_OPERATORS = {
    "eq", "neq", "gt", "gte", "lt", "lte",
    "contains", "in", "is_null", "not_null",
    "is_empty", "not_empty"
}


def evaluate_condition(val_a: Any, op: str, val_b: Any) -> bool:
  """Evaluates comparison operator safely without eval."""
  if op == "eq":
    return val_a == val_b
  elif op == "neq":
    return val_a != val_b
  elif op == "is_null":
    return val_a is None
  elif op == "not_null":
    return val_a is not None
  elif op == "is_empty":
    if val_a is None:
      return True
    if isinstance(val_a, (str, list, dict, tuple, set)):
      return len(val_a) == 0
    return False
  elif op == "not_empty":
    if val_a is None:
      return False
    if isinstance(val_a, (str, list, dict, tuple, set)):
      return len(val_a) > 0
    return True
  elif op == "contains":
    if val_a is None:
      return False
    if isinstance(val_a, (str, list, dict, tuple, set)):
      return val_b in val_a
    return False
  elif op == "in":
    if val_b is None:
      return False
    if isinstance(val_b, (str, list, dict, tuple, set)):
      return val_a in val_b
    return False
  elif op in ("gt", "gte", "lt", "lte"):
    try:
      # Compare numeric or string values safely
      if op == "gt":
        return val_a > val_b
      elif op == "gte":
        return val_a >= val_b
      elif op == "lt":
        return val_a < val_b
      elif op == "lte":
        return val_a <= val_b
    except TypeError:
      return False
  return False


class ConditionNode(BaseNode):
  """Evaluates supported comparison operators against typed values, producing true/false branch outcomes."""

  @property
  def type_name(self) -> str:
    return "condition"

  @property
  def description(self) -> str:
    return "Evaluates typed conditions to select true or false branch execution."

  @property
  def input_ports(self) -> List[PortDefinition]:
    return [
        PortDefinition(
            name="value_a",
            port_type=PortType.ANY,
            description="Primary value to test",
            required=True,
        ),
        PortDefinition(
            name="value_b",
            port_type=PortType.ANY,
            description="Comparison baseline (optional if configured in node)",
            required=False,
            default_value=None,
        ),
    ]

  @property
  def output_ports(self) -> List[PortDefinition]:
    return [
        PortDefinition(
            name="true",
            port_type=PortType.ANY,
            description="Output emitted if condition evaluates to true",
            required=False,
        ),
        PortDefinition(
            name="false",
            port_type=PortType.ANY,
            description="Output emitted if condition evaluates to false",
            required=False,
        ),
    ]

  def validate_config(self, config: Dict[str, Any]) -> List[str]:
    errors = []
    op = config.get("operator", "eq")
    if op not in SUPPORTED_OPERATORS:
      errors.append(
          f"Unsupported operator '{op}'. Supported: {sorted(list(SUPPORTED_OPERATORS))}"
      )
    return errors

  async def execute(
      self, inputs: Dict[str, Any], config: Dict[str, Any], context: Any
  ) -> NodeExecutionResult:
    op = config.get("operator", "eq")
    val_a = inputs.get("value_a")

    # Value B can come from input port or fallback to config
    val_b = inputs.get("value_b")
    if val_b is None and "value_b" in config:
      val_b = config["value_b"]

    outcome = evaluate_condition(val_a, op, val_b)
    branch = "true" if outcome else "false"
    payload = val_a if val_a is not None else inputs

    return NodeExecutionResult(
        status=NodeExecutionStatus.COMPLETED,
        outputs={branch: payload},
        selected_branches=[branch],
        execution_metadata={
            "operator": op,
            "outcome": outcome,
            "selected_branch": branch,
        },
    )
