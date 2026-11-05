"""Merge Node — Deterministic Input Combination."""

import copy
from typing import Any, Dict, List
from engine.nodes.base import BaseNode, NodeExecutionResult, NodeExecutionStatus
from engine.schemas.workflow import PortDefinition, PortType


class MergeNode(BaseNode):
  """Combines outputs from multiple completed dependencies according to a deterministic policy."""

  @property
  def type_name(self) -> str:
    return "merge"

  @property
  def description(self) -> str:
    return (
        "Combines inputs from multiple upstream nodes into a consolidated"
        " payload."
    )

  @property
  def input_ports(self) -> List[PortDefinition]:
    return [
        PortDefinition(
            name="in_1",
            port_type=PortType.ANY,
            description="First input stream",
            required=False,
        ),
        PortDefinition(
            name="in_2",
            port_type=PortType.ANY,
            description="Second input stream",
            required=False,
        ),
        PortDefinition(
            name="in_3",
            port_type=PortType.ANY,
            description="Third input stream",
            required=False,
        ),
    ]

  @property
  def output_ports(self) -> List[PortDefinition]:
    return [
        PortDefinition(
            name="merged",
            port_type=PortType.ANY,
            description="Consolidated output",
            required=True,
        )
    ]

  def validate_config(self, config: Dict[str, Any]) -> List[str]:
    errors = []
    policy = config.get("policy", "combine_keys")
    valid_policies = {"combine_keys", "as_list", "first_completed"}
    if policy not in valid_policies:
      errors.append(
          f"Invalid merge policy '{policy}'. Supported: {sorted(list(valid_policies))}"
      )

    conflict_policy = config.get("conflict_policy", "fail")
    valid_conflicts = {"fail", "overwrite_with_last", "keep_first"}
    if conflict_policy not in valid_conflicts:
      errors.append(
          f"Invalid conflict policy '{conflict_policy}'. Supported: {sorted(list(valid_conflicts))}"
      )

    return errors

  async def execute(
      self, inputs: Dict[str, Any], config: Dict[str, Any], context: Any
  ) -> NodeExecutionResult:
    policy = config.get("policy", "combine_keys")
    conflict_policy = config.get("conflict_policy", "fail")

    # Collect active inputs sorted by port name for deterministic processing
    active_inputs = [
        (k, v)
        for k, v in sorted(inputs.items(), key=lambda x: x[0])
        if v is not None
    ]

    if not active_inputs:
      return NodeExecutionResult(
          status=NodeExecutionStatus.COMPLETED,
          outputs={"merged": {}},
          execution_metadata={"policy": policy, "item_count": 0},
      )

    if policy == "first_completed":
      # Note: 'first_completed' is INHERENTLY NONDETERMINISTIC across runs with concurrent branches,
      # as completion order depends on asynchronous scheduling and runtime duration.
      selected_val = active_inputs[0][1]
      selected_port = active_inputs[0][0]

      if context and hasattr(context, "get_earliest_completed_source") and getattr(context, "current_node_id", None):
        earliest_src = context.get_earliest_completed_source(context.current_node_id)
        if earliest_src and earliest_src in context.node_outputs:
          src_out = context.node_outputs[earliest_src]
          for p_name, p_val in active_inputs:
            if p_val == src_out or (isinstance(p_val, list) and src_out in p_val):
              selected_val = p_val
              selected_port = p_name
              break

      return NodeExecutionResult(
          status=NodeExecutionStatus.COMPLETED,
          outputs={"merged": selected_val},
          execution_metadata={
              "policy": policy,
              "selected_port": selected_port,
              "determinism": "nondeterministic_race_winner",
          },
      )

    if policy == "as_list":
      merged_list = []
      for _, item in active_inputs:
        if isinstance(item, list):
          merged_list.extend(item)
        else:
          merged_list.append(item)
      return NodeExecutionResult(
          status=NodeExecutionStatus.COMPLETED,
          outputs={"merged": merged_list},
          execution_metadata={"policy": policy, "count": len(merged_list)},
      )

    if policy == "combine_keys":
      merged_dict: Dict[str, Any] = {}
      for port_name, raw_item in active_inputs:
        item_list = raw_item if isinstance(raw_item, list) else [raw_item]
        for item in item_list:
          if not isinstance(item, dict):
            # Wrap non-dictionary into a keyed dict using port name
            item = {port_name: item}

          for k, v in item.items():
            if k in merged_dict:
              if conflict_policy == "fail":
                return NodeExecutionResult(
                    status=NodeExecutionStatus.FAILED,
                    error_message=(
                        f"Merge conflict detected on key '{k}' from port"
                        f" '{port_name}'. Explicit resolution policy required."
                    ),
                    error_details={
                        "conflicting_key": k,
                        "existing_value": str(merged_dict[k]),
                        "incoming_value": str(v),
                    },
                )
              elif conflict_policy == "keep_first":
                continue
              elif conflict_policy == "overwrite_with_last":
                merged_dict[k] = copy.deepcopy(v)
            else:
              merged_dict[k] = copy.deepcopy(v)

      return NodeExecutionResult(
          status=NodeExecutionStatus.COMPLETED,
          outputs={"merged": merged_dict},
          execution_metadata={
              "policy": policy,
              "key_count": len(merged_dict),
              "conflict_policy": conflict_policy,
          },
      )

    return NodeExecutionResult(
        status=NodeExecutionStatus.FAILED,
        error_message=f"Unsupported merge policy: {policy}",
    )
