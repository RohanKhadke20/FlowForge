"""Execution Context & Data Flow Management."""

import asyncio
from typing import Any, Dict, List, Optional, Set
from engine.execution.state import NodeRunState, NodeRunStateMachine
from engine.schemas.workflow import WorkflowEdge


class ExecutionContext:
  """Thread-safe and async-safe runtime context holding workflow execution state,

  node outputs, active branches, and cooperative cancellation tokens.
  """

  def __init__(
      self,
      run_id: str,
      edges: List[WorkflowEdge],
      initial_inputs: Optional[Dict[str, Any]] = None,
  ):
    self.run_id = run_id
    self.edges = edges
    self.initial_inputs = initial_inputs or {}
    self.node_outputs: Dict[str, Dict[str, Any]] = {}
    self.node_state_machines: Dict[str, NodeRunStateMachine] = {}
    self.selected_branches: Dict[str, Set[str]] = {}
    self.skipped_nodes: Set[str] = set()
    self.node_completion_order: List[str] = []
    self.current_node_id: Optional[str] = None
    self.cancel_event = asyncio.Event()
    self._lock = asyncio.Lock()

    # Pre-index incoming edges by target node ID, sorted deterministically
    self._incoming_edges: Dict[str, List[WorkflowEdge]] = {}
    for edge in self.edges:
      self._incoming_edges.setdefault(edge.target, []).append(edge)

    # Sort incoming edges deterministically by target_handle, source_id, source_handle, edge_id
    for target_nid, incoming_list in self._incoming_edges.items():
      incoming_list.sort(
          key=lambda e: (
              e.target_handle or "",
              e.source,
              e.source_handle or "",
              e.id,
          )
      )

  def register_node(self, node_id: str):
    self.node_state_machines[node_id] = NodeRunStateMachine(node_id)

  def get_node_state(self, node_id: str) -> Optional[NodeRunState]:
    machine = self.node_state_machines.get(node_id)
    return machine.current_state if machine else None

  def set_node_output(
      self,
      node_id: str,
      outputs: Dict[str, Any],
      selected_branches: Optional[List[str]] = None,
  ):
    self.node_outputs[node_id] = outputs
    if node_id not in self.node_completion_order:
      self.node_completion_order.append(node_id)
    if selected_branches is not None:
      self.selected_branches[node_id] = set(selected_branches)

  def get_earliest_completed_source(self, node_id: str) -> Optional[str]:
    """Returns the source node ID that completed earliest among upstream dependencies."""
    incoming = self._incoming_edges.get(node_id, [])
    source_ids = {e.source for e in incoming if e.source in self.node_outputs}
    for completed_id in self.node_completion_order:
      if completed_id in source_ids:
        return completed_id
    return None

  def get_inputs_for_node(self, node_id: str) -> Dict[str, Any]:
    """Assembles input dictionary for target node from its incoming edges."""
    inputs: Dict[str, Any] = {}
    incoming = self._incoming_edges.get(node_id, [])

    for edge in incoming:
      src_id = edge.source
      src_handle = edge.source_handle
      tgt_handle = edge.target_handle

      # Check if source branch was explicitly selected
      if src_id in self.selected_branches:
        if src_handle and src_handle not in self.selected_branches[src_id]:
          # Branch was unselected (e.g., false branch on true outcome)
          continue

      src_outputs = self.node_outputs.get(src_id, {})
      if src_handle:
        val = src_outputs.get(src_handle)
      else:
        # Default to first output or raw dict
        val = next(iter(src_outputs.values())) if src_outputs else None

      if tgt_handle:
        if tgt_handle in inputs:
          existing = inputs[tgt_handle]
          if isinstance(existing, list):
            existing.append(val)
          else:
            inputs[tgt_handle] = [existing, val]
        else:
          inputs[tgt_handle] = val
      else:
        # If no handle specified, merge or set
        if isinstance(val, dict):
          inputs.update(val)
        else:
          inputs["input"] = val

    return inputs

  def should_skip_node(self, node_id: str, dependencies: Set[str]) -> bool:
    """Determines if a node should be skipped due to unselected condition branches or skipped dependencies."""
    if not dependencies:
      return False

    incoming = self._incoming_edges.get(node_id, [])
    if not incoming:
      return True

    # If all incoming edges originate from unselected branches or skipped nodes
    all_incoming_unreachable = True
    for edge in incoming:
      src_id = edge.source
      src_state = self.get_node_state(src_id)

      if src_state == NodeRunState.SKIPPED:
        continue

      if src_id in self.selected_branches:
        if (
            edge.source_handle
            and edge.source_handle not in self.selected_branches[src_id]
        ):
          continue

      # If we reach here, this incoming edge is active and reachable
      all_incoming_unreachable = False
      break

    return all_incoming_unreachable
