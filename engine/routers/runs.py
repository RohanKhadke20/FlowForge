"""FlowForge Workflow Execution and Run Lifecycle API Router."""

import asyncio
from datetime import datetime, timezone
import json
from typing import Any, Dict, List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from pydantic import BaseModel, Field

from engine.auth import verify_session_token
from engine.config import get_settings
from engine.dag.validator import DAGValidator
from engine.events.bus import default_event_bus
from engine.events.types import ExecutionEvent, ExecutionEventType
from engine.execution.coordinator import ExecutionCoordinator
from engine.execution.policies import (
    ExecutionConfig,
    FailurePolicy,
    RetryPolicy,
    TimeoutPolicy,
)
from engine.execution.state import WorkflowRunState
from engine.persistence.db import get_connection
from engine.persistence.runs import RunRepository
from engine.schemas.workflow import WorkflowGraph

router = APIRouter(tags=["Execution Engine"])

# Active running executions: run_id -> (asyncio.Task, ExecutionContext)
_active_runs: Dict[str, tuple[asyncio.Task, Any]] = {}


class ValidateGraphRequest(BaseModel):
  graph: Optional[WorkflowGraph] = None


class ValidationResponse(BaseModel):
  is_valid: bool
  topological_order: List[str] = Field(default_factory=list)
  execution_levels: List[List[str]] = Field(default_factory=list)
  errors: List[Dict[str, Any]] = Field(default_factory=list)


class StartRunRequest(BaseModel):
  inputs: Optional[Dict[str, Any]] = Field(default_factory=dict)
  max_concurrency: int = Field(default=4, ge=1, le=16)
  workflow_timeout_seconds: float = Field(default=60.0, ge=1.0, le=3600.0)
  node_timeout_seconds: float = Field(default=10.0, ge=0.5, le=300.0)
  max_retries: int = Field(default=0, ge=0, le=5)
  failure_policy: FailurePolicy = FailurePolicy.FAIL_FAST


class StartRunResponse(BaseModel):
  run_id: str
  workflow_id: str
  version_number: int
  status: str
  created_at: str


@router.post(
    "/api/workflows/{workflow_id}/validate",
    response_model=ValidationResponse,
    dependencies=[Depends(verify_session_token)],
)
async def validate_workflow_graph(
    workflow_id: str, payload: Optional[ValidateGraphRequest] = None
):
  """Validates a workflow graph without executing it."""
  graph = payload.graph if (payload and payload.graph) else None

  if not graph:
    # Retrieve active version from database
    async with get_connection() as db:
      async with db.execute(
          """
          SELECT graph_definition FROM workflow_versions
          WHERE workflow_id = ?
          ORDER BY version_number DESC LIMIT 1
          """,
          (workflow_id,),
      ) as cursor:
        row = await cursor.fetchone()
        if not row:
          raise HTTPException(
              status_code=status.HTTP_404_NOT_FOUND,
              detail=f"Workflow '{workflow_id}' or its version was not found.",
          )
        graph = WorkflowGraph.model_validate_json(row["graph_definition"])

  validator = DAGValidator()
  res = validator.validate(graph)
  return ValidationResponse(
      is_valid=res.is_valid,
      topological_order=res.topological_order,
      execution_levels=res.execution_levels,
      errors=[
          {
              "code": e.code,
              "message": e.message,
              "node_id": e.node_id,
              "edge_id": e.edge_id,
              "details": e.details,
          }
          for e in res.errors
      ],
  )


@router.post(
    "/api/workflows/{workflow_id}/runs",
    response_model=StartRunResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_session_token)],
)
async def start_workflow_run(
    workflow_id: str, payload: Optional[StartRunRequest] = None
):
  """Initializes and begins asynchronous execution of a workflow."""
  req = payload or StartRunRequest()

  # Retrieve active workflow version
  async with get_connection() as db:
    async with db.execute(
        """
        SELECT version_number, graph_definition FROM workflow_versions
        WHERE workflow_id = ?
        ORDER BY version_number DESC LIMIT 1
        """,
        (workflow_id,),
    ) as cursor:
      row = await cursor.fetchone()
      if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workflow '{workflow_id}' has no published version to run.",
        )
      version_number = row["version_number"]
      graph = WorkflowGraph.model_validate_json(row["graph_definition"])

  run_id = f"run_{uuid.uuid4().hex[:12]}"

  # Persist initial run record in SQLite
  run_record = await RunRepository.create_workflow_run(
      run_id=run_id,
      workflow_id=workflow_id,
      version_number=version_number,
      status=WorkflowRunState.PENDING,
      trigger_source="manual",
      inputs=req.inputs,
  )

  # Build execution configuration
  exec_config = ExecutionConfig(
      max_concurrency=req.max_concurrency,
      failure_policy=req.failure_policy,
      retry_policy=RetryPolicy(max_attempts=req.max_retries + 1),
      timeout_policy=TimeoutPolicy(
          workflow_timeout_seconds=req.workflow_timeout_seconds,
          node_timeout_seconds=req.node_timeout_seconds,
      ),
  )

  coordinator = ExecutionCoordinator(event_bus=default_event_bus)

  # Spawn execution in background
  async def run_worker():
    try:
      result = await coordinator.execute(
          graph=graph,
          initial_inputs=req.inputs,
          config=exec_config,
          run_id=run_id,
      )
      # Persist completion
      await RunRepository.update_workflow_run(
          run_id=run_id,
          status=result.status,
          outputs=result.outputs,
          error=result.error,
          started_at=result.started_at,
          ended_at=result.ended_at,
          duration_ms=result.duration_ms,
      )
      # Persist node runs
      for nid, nstate in result.node_states.items():
        node_obj = next((n for n in graph.nodes if n.id == nid), None)
        node_type = node_obj.type if node_obj else "unknown"
        node_out = result.node_outputs.get(nid, {})
        await RunRepository.upsert_node_run(
            run_id=run_id,
            node_id=nid,
            node_type=node_type,
            status=nstate,
            outputs=node_out,
        )
    except asyncio.CancelledError:
      now_iso = datetime.now(timezone.utc).isoformat()
      await RunRepository.update_workflow_run(
          run_id=run_id,
          status=WorkflowRunState.CANCELLED,
          error="Execution was cancelled by user request.",
          ended_at=now_iso,
      )
    except Exception as exc:
      now_iso = datetime.now(timezone.utc).isoformat()
      await RunRepository.update_workflow_run(
          run_id=run_id,
          status=WorkflowRunState.FAILED,
          error=str(exc),
          ended_at=now_iso,
      )
    finally:
      _active_runs.pop(run_id, None)

  task = asyncio.create_task(run_worker())
  _active_runs[run_id] = (task, coordinator)

  return StartRunResponse(
      run_id=run_id,
      workflow_id=workflow_id,
      version_number=version_number,
      status=WorkflowRunState.PENDING.value,
      created_at=run_record["created_at"],
  )


@router.get(
    "/api/runs/{run_id}",
    dependencies=[Depends(verify_session_token)],
)
async def get_run_status(run_id: str):
  """Retrieves status and metadata for a specific workflow execution run."""
  run = await RunRepository.get_workflow_run(run_id)
  if not run:
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Run '{run_id}' not found.",
    )
  return run


@router.get(
    "/api/runs/{run_id}/nodes",
    dependencies=[Depends(verify_session_token)],
)
async def get_run_nodes(run_id: str):
  """Retrieves node-level execution details for a specific run."""
  nodes = await RunRepository.get_node_runs(run_id)
  return nodes


@router.get(
    "/api/runs/{run_id}/events",
    dependencies=[Depends(verify_session_token)],
)
async def get_run_events(run_id: str):
  """Retrieves audit execution events for a specific run."""
  events = await RunRepository.get_run_events(run_id)
  return events


@router.post(
    "/api/runs/{run_id}/cancel",
    dependencies=[Depends(verify_session_token)],
)
async def cancel_run(run_id: str):
  """Requests immediate cooperative cancellation of an active workflow execution run."""
  if run_id in _active_runs:
    task, coord = _active_runs[run_id]
    if hasattr(coord, "cancel"):
      coord.cancel(run_id)
    task.cancel()
    return {"run_id": run_id, "status": "CANCELLING"}

  run = await RunRepository.get_workflow_run(run_id)
  if not run:
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Run '{run_id}' not found.",
    )
  return {"run_id": run_id, "status": run["status"]}


@router.get(
    "/api/workflows/{workflow_id}/runs",
    dependencies=[Depends(verify_session_token)],
)
async def list_workflow_runs(workflow_id: str, limit: int = 50):
  """Lists execution run history for a given workflow."""
  runs = await RunRepository.list_workflow_runs(workflow_id, limit=limit)
  return runs


@router.websocket("/api/ws/runs/{run_id}")
async def run_events_websocket(
    websocket: WebSocket,
    run_id: str,
    token: Optional[str] = Query(default=None),
):
  """Authenticated WebSocket endpoint for real-time workflow execution event streaming."""
  # Enforce session token authentication
  settings = get_settings()
  auth_header = websocket.headers.get("x-flowforge-token")
  provided_token = token or auth_header

  if not provided_token or provided_token != settings.auth_token:
    await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
    return

  await websocket.accept()
  queue = default_event_bus.subscribe(run_id)

  try:
    while True:
      event: ExecutionEvent = await queue.get()
      payload = {
          "run_id": event.run_id,
          "event_type": event.event_type.value,
          "node_id": event.node_id,
          "timestamp": event.timestamp,
          "payload": event.payload,
      }
      await websocket.send_text(json.dumps(payload))
  except WebSocketDisconnect:
    pass
  finally:
    default_event_bus.unsubscribe(run_id, queue)
