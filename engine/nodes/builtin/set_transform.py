"""Set/Transform Node — Deterministic Data Reshaping."""

from typing import Any, Dict, List
import copy
from engine.nodes.base import BaseNode, NodeExecutionResult, NodeExecutionStatus
from engine.schemas.workflow import PortDefinition, PortType


def get_nested_value(data: Any, path: str) -> Any:
  """Extracts nested value using dot notation safely without eval."""
  if not path:
    return data
  parts = path.split(".")
  curr = data
  for part in parts:
    if isinstance(curr, dict):
      if part in curr:
        curr = curr[part]
      else:
        return None
    elif isinstance(curr, (list, tuple)):
      try:
        idx = int(part)
        if 0 <= idx < len(curr):
          curr = curr[idx]
        else:
          return None
      except ValueError:
        return None
    else:
      return None
  return curr


class SetTransformNode(BaseNode):
  """Performs deterministic JSON/data transformation without dynamic code execution."""

  @property
  def type_name(self) -> str:
    return "set"

  @property
  def description(self) -> str:
    return "Transforms input data deterministically using configurable field rules."

  @property
  def input_ports(self) -> List[PortDefinition]:
    return [
        PortDefinition(
            name="input",
            port_type=PortType.ANY,
            description="Source data payload to transform",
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
            description="Transformed output data payload",
            required=True,
        )
    ]

  def validate_config(self, config: Dict[str, Any]) -> List[str]:
    errors = []
    set_fields = config.get("set_fields")
    if set_fields is not None and not isinstance(set_fields, dict):
      errors.append("Config 'set_fields' must be a dictionary of key-value pairs")

    extract_fields = config.get("extract_fields")
    if extract_fields is not None and not isinstance(extract_fields, dict):
      errors.append("Config 'extract_fields' must be a dictionary of target_key: dot_path")

    pick_keys = config.get("pick_keys")
    if pick_keys is not None and not isinstance(pick_keys, list):
      errors.append("Config 'pick_keys' must be a list of string keys")

    omit_keys = config.get("omit_keys")
    if omit_keys is not None and not isinstance(omit_keys, list):
      errors.append("Config 'omit_keys' must be a list of string keys")

    return errors

  async def execute(
      self, inputs: Dict[str, Any], config: Dict[str, Any], context: Any
  ) -> NodeExecutionResult:
    source_input = inputs.get("input", {})
    pass_through = config.get("pass_through", True)

    if isinstance(source_input, dict):
      result: Dict[str, Any] = copy.deepcopy(source_input) if pass_through else {}
    else:
      result = {"value": source_input} if pass_through else {}

    # 1. Apply pick_keys
    pick_keys = config.get("pick_keys")
    if pick_keys and isinstance(result, dict):
      result = {k: v for k, v in result.items() if k in pick_keys}

    # 2. Apply omit_keys
    omit_keys = config.get("omit_keys")
    if omit_keys and isinstance(result, dict):
      for k in omit_keys:
        result.pop(k, None)

    # 3. Apply extract_fields (nested path lookup)
    extract_fields = config.get("extract_fields", {})
    if isinstance(extract_fields, dict):
      for target_key, path in extract_fields.items():
        if isinstance(path, str):
          val = get_nested_value(source_input, path)
          result[target_key] = val

    # 4. Apply set_fields (constant/literal assignments)
    set_fields = config.get("set_fields", {})
    if isinstance(set_fields, dict):
      for target_key, val in set_fields.items():
        result[target_key] = copy.deepcopy(val)

    return NodeExecutionResult(
        status=NodeExecutionStatus.COMPLETED,
        outputs={"output": result},
        execution_metadata={"transformed_keys": list(result.keys()) if isinstance(result, dict) else []},
    )
