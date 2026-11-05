"""Unit Tests for WorkflowRun and NodeRun State Machines."""

import pytest
from engine.execution.state import (
    WorkflowRunState,
    NodeRunState,
    WorkflowRunStateMachine,
    NodeRunStateMachine,
    InvalidStateTransitionError,
    is_workflow_terminal,
    is_node_terminal,
)


def test_workflow_state_machine_valid_happy_path():
    sm = WorkflowRunStateMachine("run_1")
    assert sm.current_state == WorkflowRunState.PENDING
    assert sm.started_at is None
    assert sm.ended_at is None

    sm.transition_to(WorkflowRunState.VALIDATING)
    assert sm.current_state == WorkflowRunState.VALIDATING

    sm.transition_to(WorkflowRunState.QUEUED)
    assert sm.current_state == WorkflowRunState.QUEUED

    sm.transition_to(WorkflowRunState.RUNNING)
    assert sm.current_state == WorkflowRunState.RUNNING
    assert sm.started_at is not None

    sm.transition_to(WorkflowRunState.COMPLETED)
    assert sm.current_state == WorkflowRunState.COMPLETED
    assert sm.ended_at is not None
    assert is_workflow_terminal(sm.current_state) is True


def test_workflow_state_machine_invalid_transitions():
    sm = WorkflowRunStateMachine("run_2")

    # Cannot transition directly from PENDING to RUNNING
    with pytest.raises(InvalidStateTransitionError):
        sm.transition_to(WorkflowRunState.RUNNING)

    # Valid transition to VALIDATING
    sm.transition_to(WorkflowRunState.VALIDATING)

    # Cannot transition from VALIDATING to COMPLETED
    with pytest.raises(InvalidStateTransitionError):
        sm.transition_to(WorkflowRunState.COMPLETED)

    # Transition to FAILED is valid
    sm.transition_to(WorkflowRunState.FAILED)
    assert is_workflow_terminal(sm.current_state) is True

    # Terminal state cannot transition anywhere!
    with pytest.raises(InvalidStateTransitionError):
        sm.transition_to(WorkflowRunState.RUNNING)

    with pytest.raises(InvalidStateTransitionError):
        sm.transition_to(WorkflowRunState.PENDING)


def test_node_state_machine_valid_and_retrying():
    sm = NodeRunStateMachine("node_1")
    assert sm.current_state == NodeRunState.PENDING

    sm.transition_to(NodeRunState.READY)
    assert sm.current_state == NodeRunState.READY

    sm.transition_to(NodeRunState.RUNNING)
    assert sm.current_state == NodeRunState.RUNNING
    assert sm.attempt_count == 1
    assert sm.started_at is not None

    # Transition to RETRYING
    sm.transition_to(NodeRunState.RETRYING)
    assert sm.current_state == NodeRunState.RETRYING

    # Transition back to RUNNING increments attempt_count
    sm.transition_to(NodeRunState.RUNNING)
    assert sm.current_state == NodeRunState.RUNNING
    assert sm.attempt_count == 2

    # Transition to COMPLETED
    sm.transition_to(NodeRunState.COMPLETED)
    assert sm.current_state == NodeRunState.COMPLETED
    assert sm.ended_at is not None
    assert is_node_terminal(sm.current_state) is True


def test_node_state_machine_invalid_transitions():
    sm = NodeRunStateMachine("node_2")

    # Cannot transition directly from PENDING to COMPLETED
    with pytest.raises(InvalidStateTransitionError):
        sm.transition_to(NodeRunState.COMPLETED)

    # Terminal state immutability
    sm.transition_to(NodeRunState.SKIPPED)
    assert sm.current_state == NodeRunState.SKIPPED

    with pytest.raises(InvalidStateTransitionError):
        sm.transition_to(NodeRunState.RUNNING)
