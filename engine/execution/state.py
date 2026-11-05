"""FlowForge Dual-Level State Machine Architecture.

Implements explicit, validated state machines for WorkflowRun and NodeRun.
ADR-014 Conformance.
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Dict, Optional, Set


class InvalidStateTransitionError(ValueError):
  """Raised when an illegal state transition is attempted."""

  pass


class WorkflowRunState(str, Enum):
  """Lifecycle states for a workflow execution run."""

  PENDING = "PENDING"
  VALIDATING = "VALIDATING"
  QUEUED = "QUEUED"
  RUNNING = "RUNNING"
  COMPLETED = "COMPLETED"
  FAILED = "FAILED"
  CANCELLED = "CANCELLED"
  TIMED_OUT = "TIMED_OUT"


class NodeRunState(str, Enum):
  """Lifecycle states for an individual node execution inside a run."""

  PENDING = "PENDING"
  READY = "READY"
  RUNNING = "RUNNING"
  RETRYING = "RETRYING"
  COMPLETED = "COMPLETED"
  FAILED = "FAILED"
  SKIPPED = "SKIPPED"
  CANCELLED = "CANCELLED"
  TIMED_OUT = "TIMED_OUT"


# Explicit valid transition maps
LEGAL_WORKFLOW_TRANSITIONS: Dict[WorkflowRunState, Set[WorkflowRunState]] = {
    WorkflowRunState.PENDING: {
        WorkflowRunState.VALIDATING,
        WorkflowRunState.CANCELLED,
    },
    WorkflowRunState.VALIDATING: {
        WorkflowRunState.QUEUED,
        WorkflowRunState.FAILED,
        WorkflowRunState.CANCELLED,
    },
    WorkflowRunState.QUEUED: {
        WorkflowRunState.RUNNING,
        WorkflowRunState.CANCELLED,
    },
    WorkflowRunState.RUNNING: {
        WorkflowRunState.COMPLETED,
        WorkflowRunState.FAILED,
        WorkflowRunState.CANCELLED,
        WorkflowRunState.TIMED_OUT,
    },
    # Terminal states have no valid transitions
    WorkflowRunState.COMPLETED: set(),
    WorkflowRunState.FAILED: set(),
    WorkflowRunState.CANCELLED: set(),
    WorkflowRunState.TIMED_OUT: set(),
}

LEGAL_NODE_TRANSITIONS: Dict[NodeRunState, Set[NodeRunState]] = {
    NodeRunState.PENDING: {
        NodeRunState.READY,
        NodeRunState.SKIPPED,
        NodeRunState.CANCELLED,
    },
    NodeRunState.READY: {
        NodeRunState.RUNNING,
        NodeRunState.CANCELLED,
    },
    NodeRunState.RUNNING: {
        NodeRunState.COMPLETED,
        NodeRunState.RETRYING,
        NodeRunState.FAILED,
        NodeRunState.CANCELLED,
        NodeRunState.TIMED_OUT,
    },
    NodeRunState.RETRYING: {
        NodeRunState.RUNNING,
        NodeRunState.CANCELLED,
        NodeRunState.FAILED,
    },
    # Terminal states have no valid transitions
    NodeRunState.COMPLETED: set(),
    NodeRunState.FAILED: set(),
    NodeRunState.SKIPPED: set(),
    NodeRunState.CANCELLED: set(),
    NodeRunState.TIMED_OUT: set(),
}


def is_workflow_terminal(state: WorkflowRunState) -> bool:
  return state in (
      WorkflowRunState.COMPLETED,
      WorkflowRunState.FAILED,
      WorkflowRunState.CANCELLED,
      WorkflowRunState.TIMED_OUT,
  )


def is_node_terminal(state: NodeRunState) -> bool:
  return state in (
      NodeRunState.COMPLETED,
      NodeRunState.FAILED,
      NodeRunState.SKIPPED,
      NodeRunState.CANCELLED,
      NodeRunState.TIMED_OUT,
  )


class WorkflowRunStateMachine:
  """Manages and validates workflow run lifecycle transitions."""

  def __init__(self, run_id: str, initial_state: WorkflowRunState = WorkflowRunState.PENDING):
    self.run_id = run_id
    self._current_state = initial_state
    self.started_at: Optional[str] = None
    self.ended_at: Optional[str] = None
    self.last_transition_at: str = datetime.now(timezone.utc).isoformat()

  @property
  def current_state(self) -> WorkflowRunState:
    return self._current_state

  def transition_to(self, new_state: WorkflowRunState) -> WorkflowRunState:
    now_iso = datetime.now(timezone.utc).isoformat()
    if new_state not in LEGAL_WORKFLOW_TRANSITIONS.get(self._current_state, set()):
      raise InvalidStateTransitionError(
          f"Illegal workflow run transition from '{self._current_state.value}'"
          f" to '{new_state.value}' for run '{self.run_id}'."
      )

    if new_state == WorkflowRunState.RUNNING and not self.started_at:
      self.started_at = now_iso

    if is_workflow_terminal(new_state) and not self.ended_at:
      self.ended_at = now_iso

    self._current_state = new_state
    self.last_transition_at = now_iso
    return self._current_state


class NodeRunStateMachine:
  """Manages and validates individual node run lifecycle transitions."""

  def __init__(self, node_id: str, initial_state: NodeRunState = NodeRunState.PENDING):
    self.node_id = node_id
    self._current_state = initial_state
    self.started_at: Optional[str] = None
    self.ended_at: Optional[str] = None
    self.attempt_count: int = 0
    self.last_transition_at: str = datetime.now(timezone.utc).isoformat()

  @property
  def current_state(self) -> NodeRunState:
    return self._current_state

  def transition_to(self, new_state: NodeRunState) -> NodeRunState:
    now_iso = datetime.now(timezone.utc).isoformat()
    if new_state not in LEGAL_NODE_TRANSITIONS.get(self._current_state, set()):
      raise InvalidStateTransitionError(
          f"Illegal node run transition from '{self._current_state.value}'"
          f" to '{new_state.value}' for node '{self.node_id}'."
      )

    if new_state == NodeRunState.RUNNING:
      self.attempt_count += 1
      if not self.started_at:
        self.started_at = now_iso

    if is_node_terminal(new_state) and not self.ended_at:
      self.ended_at = now_iso

    self._current_state = new_state
    self.last_transition_at = now_iso
    return self._current_state
