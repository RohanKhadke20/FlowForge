"""FlowForge Asynchronous Workflow Execution Coordinator.

Implements bounded concurrency, dependency scheduling, cooperative cancellation,
node timeouts, retry policies, and branch gating.
ADR-015 Conformance.
"""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
import time
from typing import Any, Dict, List, Optional, Set
import uuid

from engine.dag.validator import DAGValidationResult, DAGValidator
from engine.events.bus import EventBroadcaster, default_event_bus
from engine.events.types import ExecutionEvent, ExecutionEventType
from engine.execution.context import ExecutionContext
from engine.execution.policies import (
    ExecutionConfig,
    FailurePolicy,
    RetryPolicy,
    TimeoutPolicy,
)
from engine.execution.state import (
    NodeRunState,
    WorkflowRunState,
    WorkflowRunStateMachine,
    is_node_terminal,
)
from engine.nodes.base import NodeExecutionResult, NodeExecutionStatus
from engine.nodes.registry import NodeRegistry, default_registry
from engine.schemas.workflow import WorkflowGraph, WorkflowNode


@dataclass
class WorkflowRunResult:
  """Final result of a completed or terminated workflow execution."""

  run_id: str
  status: WorkflowRunState
  outputs: Dict[str, Any] = field(default_factory=dict)
  node_states: Dict[str, NodeRunState] = field(default_factory=dict)
  node_outputs: Dict[str, Dict[str, Any]] = field(default_factory=dict)
  error: Optional[str] = None
  started_at: Optional[str] = None
  ended_at: Optional[str] = None
  duration_ms: float = 0.0


class ExecutionCoordinator:
  """Orchestrates asynchronous execution of a validated DAG workflow graph."""

  def __init__(
      self,
      registry: Optional[NodeRegistry] = None,
      event_bus: Optional[EventBroadcaster] = None,
  ):
    self.registry = registry or default_registry
    self.event_bus = event_bus or default_event_bus
    self.validator = DAGValidator(self.registry)
    self._active_run_ids: Set[str] = set()
    self._active_contexts: Dict[str, ExecutionContext] = {}
    self._active_worker_tasks: Dict[str, Dict[str, asyncio.Task]] = {}

  def cancel(self, run_id: str) -> bool:
    """Cooperatively signals cancellation to an active workflow execution run."""
    ctx = self._active_contexts.get(run_id)
    if ctx:
      ctx.cancel_event.set()
      worker_tasks = self._active_worker_tasks.get(run_id, {})
      for t in worker_tasks.values():
        t.cancel()
      return True
    return False

  async def execute(
      self,
      graph: WorkflowGraph,
      initial_inputs: Optional[Dict[str, Any]] = None,
      config: Optional[ExecutionConfig] = None,
      run_id: Optional[str] = None,
  ) -> WorkflowRunResult:
    """Executes the workflow graph asynchronously within bounded concurrency and timeout limits."""
    run_id = run_id or f"run_{uuid.uuid4().hex[:12]}"
    if run_id in self._active_run_ids:
      raise ValueError(f"Duplicate execution: Run '{run_id}' is already in progress.")
    self._active_run_ids.add(run_id)

    config = config or ExecutionConfig()
    start_wall_time = time.time()

    workflow_sm = WorkflowRunStateMachine(run_id)

    # 1. Publish RUN_CREATED
    await self.event_bus.publish(
        ExecutionEvent(
            run_id=run_id,
            event_type=ExecutionEventType.RUN_CREATED,
            payload={
                "initial_inputs": initial_inputs or {},
                "max_concurrency": config.max_concurrency,
            },
        )
    )

    # 2. VALIDATING state
    workflow_sm.transition_to(WorkflowRunState.VALIDATING)
    validation: DAGValidationResult = self.validator.validate(graph)
    if not validation.is_valid:
      self._active_run_ids.discard(run_id)
      workflow_sm.transition_to(WorkflowRunState.FAILED)
      err_msg = "; ".join([e.message for e in validation.errors])
      await self.event_bus.publish(
          ExecutionEvent(
              run_id=run_id,
              event_type=ExecutionEventType.RUN_FAILED,
              payload={"error": err_msg, "validation_errors": [e.code for e in validation.errors]},
          )
      )
      return WorkflowRunResult(
          run_id=run_id,
          status=WorkflowRunState.FAILED,
          error=err_msg,
          started_at=workflow_sm.started_at,
          ended_at=workflow_sm.ended_at,
          duration_ms=(time.time() - start_wall_time) * 1000.0,
      )

    # 3. QUEUED & RUNNING state
    workflow_sm.transition_to(WorkflowRunState.QUEUED)
    workflow_sm.transition_to(WorkflowRunState.RUNNING)

    await self.event_bus.publish(
        ExecutionEvent(
            run_id=run_id,
            event_type=ExecutionEventType.RUN_STARTED,
            payload={"topological_order": validation.topological_order},
        )
    )

    context = ExecutionContext(
        run_id=run_id,
        edges=graph.edges,
        initial_inputs=initial_inputs or {},
    )
    self._active_contexts[run_id] = context

    # Register all nodes
    for node in graph.nodes:
      context.register_node(node.id)

    # Map nodes by id for quick lookup
    node_map: Dict[str, WorkflowNode] = {n.id: n for n in graph.nodes}

    # Bounded concurrency semaphore
    semaphore = asyncio.Semaphore(config.max_concurrency)

    # Track active running tasks
    active_tasks: Dict[str, asyncio.Task] = {}
    self._active_worker_tasks[run_id] = active_tasks
    completed_nodes: Set[str] = set()
    failed_nodes: Set[str] = set()
    skipped_nodes: Set[str] = set()

    # Apply workflow-level timeout if configured
    try:
      await asyncio.wait_for(
          self._run_loop(
              graph=graph,
              node_map=node_map,
              validation=validation,
              context=context,
              config=config,
              semaphore=semaphore,
              active_tasks=active_tasks,
              completed_nodes=completed_nodes,
              failed_nodes=failed_nodes,
              skipped_nodes=skipped_nodes,
              workflow_sm=workflow_sm,
          ),
          timeout=config.timeout_policy.workflow_timeout_seconds,
      )
    except asyncio.TimeoutError:
      workflow_sm.transition_to(WorkflowRunState.TIMED_OUT)
      context.cancel_event.set()
      await self.event_bus.publish(
          ExecutionEvent(
              run_id=run_id,
              event_type=ExecutionEventType.RUN_TIMED_OUT,
              payload={
                  "timeout_seconds": config.timeout_policy.workflow_timeout_seconds
              },
          )
      )
    except asyncio.CancelledError:
      context.cancel_event.set()
      self._active_run_ids.discard(run_id)
      self._active_contexts.pop(run_id, None)
      self._active_worker_tasks.pop(run_id, None)
      if workflow_sm.current_state in (
          WorkflowRunState.PENDING,
          WorkflowRunState.VALIDATING,
          WorkflowRunState.QUEUED,
          WorkflowRunState.RUNNING,
      ):
        workflow_sm.transition_to(WorkflowRunState.CANCELLED)
        await self.event_bus.publish(
            ExecutionEvent(
                run_id=run_id,
                event_type=ExecutionEventType.RUN_CANCELLED,
                payload={"reason": "Workflow run cancelled"},
            )
        )
      raise

    duration_ms = (time.time() - start_wall_time) * 1000.0

    # Determine final workflow status if not already terminal
    if not workflow_sm.current_state in (
        WorkflowRunState.COMPLETED,
        WorkflowRunState.FAILED,
        WorkflowRunState.CANCELLED,
        WorkflowRunState.TIMED_OUT,
    ):
      if context.cancel_event.is_set():
        workflow_sm.transition_to(WorkflowRunState.CANCELLED)
        await self.event_bus.publish(
            ExecutionEvent(
                run_id=run_id,
                event_type=ExecutionEventType.RUN_CANCELLED,
                payload={},
            )
        )
      elif failed_nodes:
        workflow_sm.transition_to(WorkflowRunState.FAILED)
        await self.event_bus.publish(
            ExecutionEvent(
                run_id=run_id,
                event_type=ExecutionEventType.RUN_FAILED,
                payload={"failed_nodes": list(failed_nodes)},
            )
        )
      else:
        workflow_sm.transition_to(WorkflowRunState.COMPLETED)
        await self.event_bus.publish(
            ExecutionEvent(
                run_id=run_id,
                event_type=ExecutionEventType.RUN_COMPLETED,
                payload={"completed_nodes": list(completed_nodes)},
            )
        )

    # Collect final workflow outputs (prefer end nodes, fallback to last completed node)
    final_outputs: Dict[str, Any] = {}
    end_nodes = [n for n in graph.nodes if n.type == "end"]
    if end_nodes:
      for en in end_nodes:
        if en.id in context.node_outputs:
          final_outputs.update(context.node_outputs[en.id])
    elif validation.topological_order:
      last_node_id = validation.topological_order[-1]
      final_outputs = context.node_outputs.get(last_node_id, {})

    node_states = {
        nid: sm.current_state for nid, sm in context.node_state_machines.items()
    }

    self._active_run_ids.discard(run_id)
    self._active_contexts.pop(run_id, None)
    self._active_worker_tasks.pop(run_id, None)

    return WorkflowRunResult(
        run_id=run_id,
        status=workflow_sm.current_state,
        outputs=final_outputs,
        node_states=node_states,
        node_outputs=context.node_outputs,
        error="One or more nodes failed during execution" if failed_nodes else None,
        started_at=workflow_sm.started_at,
        ended_at=workflow_sm.ended_at,
        duration_ms=duration_ms,
    )

  async def _run_loop(
      self,
      graph: WorkflowGraph,
      node_map: Dict[str, WorkflowNode],
      validation: DAGValidationResult,
      context: ExecutionContext,
      config: ExecutionConfig,
      semaphore: asyncio.Semaphore,
      active_tasks: Dict[str, asyncio.Task],
      completed_nodes: Set[str],
      failed_nodes: Set[str],
      skipped_nodes: Set[str],
      workflow_sm: WorkflowRunStateMachine,
  ):
    """Main scheduling loop evaluating node readiness and dispatching workers."""
    all_nodes = set(node_map.keys())

    try:
      while (completed_nodes | failed_nodes | skipped_nodes) != all_nodes:
        if context.cancel_event.is_set():
          break

        if failed_nodes and config.failure_policy == FailurePolicy.FAIL_FAST:
          # Fail fast: halt remaining executions
          break

        # Find eligible nodes that are PENDING and have all dependencies satisfied
        eligible_nodes: List[str] = []
        for nid in sorted(all_nodes):  # Sorted for deterministic tie-breaking
          if context.get_node_state(nid) != NodeRunState.PENDING:
            continue

          deps = validation.dependencies.get(nid, set())
          # Check if all dependencies have reached a terminal state
          deps_finished = all(
              (d in completed_nodes or d in skipped_nodes or d in failed_nodes)
              for d in deps
          )

          if deps_finished:
            # Check if any dependency failed
            has_failed_dep = any(d in failed_nodes for d in deps)
            if has_failed_dep:
              # If dependency failed, skip this node
              sm = context.node_state_machines[nid]
              sm.transition_to(NodeRunState.SKIPPED)
              skipped_nodes.add(nid)
              await self.event_bus.publish(
                  ExecutionEvent(
                      run_id=context.run_id,
                      event_type=ExecutionEventType.NODE_SKIPPED,
                      node_id=nid,
                      payload={"reason": "Upstream dependency failed"},
                  )
              )
              continue

            # Check if node should be skipped due to unselected condition branch
            if context.should_skip_node(nid, deps):
              sm = context.node_state_machines[nid]
              sm.transition_to(NodeRunState.SKIPPED)
              skipped_nodes.add(nid)
              await self.event_bus.publish(
                  ExecutionEvent(
                      run_id=context.run_id,
                      event_type=ExecutionEventType.NODE_SKIPPED,
                      node_id=nid,
                      payload={"reason": "Condition branch unselected"},
                  )
              )
              continue

            eligible_nodes.append(nid)

        # Dispatch eligible nodes
        for nid in eligible_nodes:
          sm = context.node_state_machines[nid]
          sm.transition_to(NodeRunState.READY)
          await self.event_bus.publish(
              ExecutionEvent(
                  run_id=context.run_id,
                  event_type=ExecutionEventType.NODE_READY,
                  node_id=nid,
              )
          )

          # Spawn node worker task
          task = asyncio.create_task(
              self._execute_node_worker(
                  node=node_map[nid],
                  context=context,
                  config=config,
                  semaphore=semaphore,
              )
          )
          active_tasks[nid] = task

        if not active_tasks:
          # No active tasks and no eligible nodes -> deadlock or finished
          break

        # Wait for at least one active task to complete
        done, _ = await asyncio.wait(
            active_tasks.values(),
            return_when=asyncio.FIRST_COMPLETED,
        )

        # Process completed tasks
        for nid, task in list(active_tasks.items()):
          if task in done:
            del active_tasks[nid]
            try:
              status, result = await task
              if status == NodeExecutionStatus.COMPLETED:
                completed_nodes.add(nid)
              elif status == NodeExecutionStatus.SKIPPED:
                skipped_nodes.add(nid)
              else:
                failed_nodes.add(nid)
            except asyncio.CancelledError:
              pass
            except Exception as exc:
              failed_nodes.add(nid)
    finally:
      # Cancel and await any dangling active tasks on loop exit
      if active_tasks:
        for task in active_tasks.values():
          task.cancel()
        await asyncio.gather(*active_tasks.values(), return_exceptions=True)

      # Mark remaining unexecuted nodes as CANCELLED or SKIPPED
      for nid, sm in context.node_state_machines.items():
        if sm.current_state in (NodeRunState.PENDING, NodeRunState.READY):
          sm.transition_to(NodeRunState.CANCELLED)

  async def _execute_node_worker(
      self,
      node: WorkflowNode,
      context: ExecutionContext,
      config: ExecutionConfig,
      semaphore: asyncio.Semaphore,
  ) -> tuple[NodeExecutionStatus, Optional[NodeExecutionResult]]:
    """Worker executing an individual node with semaphore concurrency, retries, and timeout."""
    node_def = self.registry.get(node.type)
    if not node_def:
      return NodeExecutionStatus.FAILED, None

    sm = context.node_state_machines[node.id]
    max_attempts = max(1, config.retry_policy.max_attempts)
    timeout_secs = config.timeout_policy.node_timeout_seconds

    for attempt in range(1, max_attempts + 1):
      if context.cancel_event.is_set():
        sm.transition_to(NodeRunState.CANCELLED)
        return NodeExecutionStatus.FAILED, None

      if attempt > 1:
        sm.transition_to(NodeRunState.RETRYING)
        await self.event_bus.publish(
            ExecutionEvent(
                run_id=context.run_id,
                event_type=ExecutionEventType.NODE_RETRYING,
                node_id=node.id,
                payload={"attempt": attempt, "max_attempts": max_attempts},
            )
        )
        try:
          await asyncio.wait_for(
              context.cancel_event.wait(),
              timeout=config.retry_policy.backoff_seconds,
          )
          sm.transition_to(NodeRunState.CANCELLED)
          return NodeExecutionStatus.FAILED, None
        except asyncio.TimeoutError:
          pass

      sm.transition_to(NodeRunState.RUNNING)
      await self.event_bus.publish(
          ExecutionEvent(
              run_id=context.run_id,
              event_type=ExecutionEventType.NODE_STARTED,
              node_id=node.id,
              payload={"attempt": attempt},
          )
      )

      # Assemble node inputs
      if node.type == "start":
        node_inputs = {"trigger_data": context.initial_inputs}
      else:
        node_inputs = context.get_inputs_for_node(node.id)

      context.current_node_id = node.id

      async with semaphore:
        try:
          exec_result: NodeExecutionResult = await asyncio.wait_for(
              node_def.execute(
                  inputs=node_inputs,
                  config=node.config,
                  context=context,
              ),
              timeout=timeout_secs,
          )

          if exec_result.status == NodeExecutionStatus.COMPLETED:
            context.set_node_output(
                node.id,
                exec_result.outputs,
                exec_result.selected_branches,
            )
            sm.transition_to(NodeRunState.COMPLETED)
            await self.event_bus.publish(
                ExecutionEvent(
                    run_id=context.run_id,
                    event_type=ExecutionEventType.NODE_COMPLETED,
                    node_id=node.id,
                    payload={
                        "outputs": exec_result.outputs,
                        "selected_branches": exec_result.selected_branches,
                    },
                )
            )
            return NodeExecutionStatus.COMPLETED, exec_result
          elif exec_result.status == NodeExecutionStatus.SKIPPED:
            sm.transition_to(NodeRunState.SKIPPED)
            await self.event_bus.publish(
                ExecutionEvent(
                    run_id=context.run_id,
                    event_type=ExecutionEventType.NODE_SKIPPED,
                    node_id=node.id,
                )
            )
            return NodeExecutionStatus.SKIPPED, exec_result
          else:
            # Node returned FAILED
            if attempt < max_attempts:
              continue
            sm.transition_to(NodeRunState.FAILED)
            await self.event_bus.publish(
                ExecutionEvent(
                    run_id=context.run_id,
                    event_type=ExecutionEventType.NODE_FAILED,
                    node_id=node.id,
                    payload={
                        "error": exec_result.error_message,
                        "details": exec_result.error_details,
                    },
                )
            )
            return NodeExecutionStatus.FAILED, exec_result

        except asyncio.TimeoutError:
          if attempt < max_attempts:
            continue
          sm.transition_to(NodeRunState.TIMED_OUT)
          await self.event_bus.publish(
              ExecutionEvent(
                  run_id=context.run_id,
                  event_type=ExecutionEventType.NODE_FAILED,
                  node_id=node.id,
                  payload={"error": f"Node timed out after {timeout_secs}s"},
              )
          )
          return NodeExecutionStatus.FAILED, None
        except asyncio.CancelledError:
          if sm.current_state in (
              NodeRunState.PENDING,
              NodeRunState.READY,
              NodeRunState.RUNNING,
              NodeRunState.RETRYING,
          ):
            sm.transition_to(NodeRunState.CANCELLED)
          await self.event_bus.publish(
              ExecutionEvent(
                  run_id=context.run_id,
                  event_type=ExecutionEventType.NODE_FAILED,
                  node_id=node.id,
                  payload={"error": "Node execution cancelled"},
              )
          )
          return NodeExecutionStatus.FAILED, None
        except Exception as exc:
          if attempt < max_attempts:
            continue
          sm.transition_to(NodeRunState.FAILED)
          await self.event_bus.publish(
              ExecutionEvent(
                  run_id=context.run_id,
                  event_type=ExecutionEventType.NODE_FAILED,
                  node_id=node.id,
                  payload={"error": str(exc)},
              )
          )
          return NodeExecutionStatus.FAILED, None

    return NodeExecutionStatus.FAILED, None
