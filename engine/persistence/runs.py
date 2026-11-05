"""Workflow Run and Execution Persistence Repository."""

from datetime import datetime, timezone
import json
from typing import Any, Dict, List, Optional
import uuid

from engine.execution.state import NodeRunState, WorkflowRunState
from engine.persistence.db import get_connection


class RunRepository:
  """Persistence repository for workflow executions, node runs, and audit events."""

  @staticmethod
  async def create_workflow_run(
      run_id: str,
      workflow_id: str,
      version_number: int,
      status: WorkflowRunState = WorkflowRunState.PENDING,
      trigger_source: str = "manual",
      inputs: Optional[Dict[str, Any]] = None,
  ) -> Dict[str, Any]:
    now_iso = datetime.now(timezone.utc).isoformat()
    inputs_json = json.dumps(inputs or {})

    async with get_connection() as db:
      await db.execute(
          """
          INSERT INTO workflow_runs (
              id, workflow_id, version_number, status, trigger_source,
              inputs, outputs, error, created_at
          ) VALUES (?, ?, ?, ?, ?, ?, '{}', NULL, ?)
          """,
          (
              run_id,
              workflow_id,
              version_number,
              status.value,
              trigger_source,
              inputs_json,
              now_iso,
          ),
      )
      await db.commit()

    return {
        "id": run_id,
        "workflow_id": workflow_id,
        "version_number": version_number,
        "status": status.value,
        "created_at": now_iso,
    }

  @staticmethod
  async def update_workflow_run(
      run_id: str,
      status: WorkflowRunState,
      outputs: Optional[Dict[str, Any]] = None,
      error: Optional[str] = None,
      started_at: Optional[str] = None,
      ended_at: Optional[str] = None,
      duration_ms: float = 0.0,
  ):
    outputs_json = json.dumps(outputs or {})
    async with get_connection() as db:
      await db.execute(
          """
          UPDATE workflow_runs
          SET status = ?, outputs = ?, error = ?, started_at = COALESCE(?, started_at),
              ended_at = ?, duration_ms = ?
          WHERE id = ?
          """,
          (
              status.value,
              outputs_json,
              error,
              started_at,
              ended_at,
              duration_ms,
              run_id,
          ),
      )
      await db.commit()

  @staticmethod
  async def get_workflow_run(run_id: str) -> Optional[Dict[str, Any]]:
    async with get_connection() as db:
      async with db.execute(
          "SELECT * FROM workflow_runs WHERE id = ?", (run_id,)
      ) as cursor:
        row = await cursor.fetchone()
        if not row:
          return None
        return {
            "id": row["id"],
            "workflow_id": row["workflow_id"],
            "version_number": row["version_number"],
            "status": row["status"],
            "trigger_source": row["trigger_source"],
            "inputs": json.loads(row["inputs"]),
            "outputs": json.loads(row["outputs"]),
            "error": row["error"],
            "started_at": row["started_at"],
            "ended_at": row["ended_at"],
            "duration_ms": row["duration_ms"],
            "created_at": row["created_at"],
        }

  @staticmethod
  async def list_workflow_runs(
      workflow_id: str, limit: int = 50
  ) -> List[Dict[str, Any]]:
    async with get_connection() as db:
      async with db.execute(
          """
          SELECT id, workflow_id, version_number, status, trigger_source,
                 error, started_at, ended_at, duration_ms, created_at
          FROM workflow_runs
          WHERE workflow_id = ?
          ORDER BY created_at DESC
          LIMIT ?
          """,
          (workflow_id, limit),
      ) as cursor:
        rows = await cursor.fetchall()
        return [
            {
                "id": r["id"],
                "workflow_id": r["workflow_id"],
                "version_number": r["version_number"],
                "status": r["status"],
                "trigger_source": r["trigger_source"],
                "error": r["error"],
                "started_at": r["started_at"],
                "ended_at": r["ended_at"],
                "duration_ms": r["duration_ms"],
                "created_at": r["created_at"],
            }
            for r in rows
        ]

  @staticmethod
  async def upsert_node_run(
      run_id: str,
      node_id: str,
      node_type: str,
      status: NodeRunState,
      inputs: Optional[Dict[str, Any]] = None,
      outputs: Optional[Dict[str, Any]] = None,
      error: Optional[str] = None,
      attempt_count: int = 0,
      started_at: Optional[str] = None,
      ended_at: Optional[str] = None,
      duration_ms: float = 0.0,
  ):
    node_run_id = f"nrun_{run_id}_{node_id}"
    inputs_json = json.dumps(inputs or {})
    outputs_json = json.dumps(outputs or {})

    async with get_connection() as db:
      await db.execute(
          """
          INSERT INTO node_runs (
              id, run_id, node_id, node_type, status, inputs, outputs, error,
              attempt_count, started_at, ended_at, duration_ms
          ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
          ON CONFLICT(id) DO UPDATE SET
              status = excluded.status,
              inputs = excluded.inputs,
              outputs = excluded.outputs,
              error = excluded.error,
              attempt_count = excluded.attempt_count,
              started_at = COALESCE(excluded.started_at, node_runs.started_at),
              ended_at = excluded.ended_at,
              duration_ms = excluded.duration_ms
          """,
          (
              node_run_id,
              run_id,
              node_id,
              node_type,
              status.value,
              inputs_json,
              outputs_json,
              error,
              attempt_count,
              started_at,
              ended_at,
              duration_ms,
          ),
      )
      await db.commit()

  @staticmethod
  async def get_node_runs(run_id: str) -> List[Dict[str, Any]]:
    async with get_connection() as db:
      async with db.execute(
          "SELECT * FROM node_runs WHERE run_id = ? ORDER BY started_at ASC",
          (run_id,),
      ) as cursor:
        rows = await cursor.fetchall()
        return [
            {
                "id": r["id"],
                "run_id": r["run_id"],
                "node_id": r["node_id"],
                "node_type": r["node_type"],
                "status": r["status"],
                "inputs": json.loads(r["inputs"]),
                "outputs": json.loads(r["outputs"]),
                "error": r["error"],
                "attempt_count": r["attempt_count"],
                "started_at": r["started_at"],
                "ended_at": r["ended_at"],
                "duration_ms": r["duration_ms"],
            }
            for r in rows
        ]

  @staticmethod
  async def record_event(
      run_id: str,
      event_type: str,
      node_id: Optional[str] = None,
      payload: Optional[Dict[str, Any]] = None,
      timestamp: Optional[str] = None,
  ):
    event_id = f"evt_{uuid.uuid4().hex[:12]}"
    now_iso = timestamp or datetime.now(timezone.utc).isoformat()
    payload_json = json.dumps(payload or {})

    async with get_connection() as db:
      await db.execute(
          """
          INSERT INTO execution_events (id, run_id, event_type, node_id, payload, timestamp)
          VALUES (?, ?, ?, ?, ?, ?)
          """,
          (event_id, run_id, event_type, node_id, payload_json, now_iso),
      )
      await db.commit()

  @staticmethod
  async def get_run_events(run_id: str) -> List[Dict[str, Any]]:
    async with get_connection() as db:
      async with db.execute(
          "SELECT * FROM execution_events WHERE run_id = ? ORDER BY timestamp ASC",
          (run_id,),
      ) as cursor:
        rows = await cursor.fetchall()
        return [
            {
                "id": r["id"],
                "run_id": r["run_id"],
                "event_type": r["event_type"],
                "node_id": r["node_id"],
                "payload": json.loads(r["payload"]),
                "timestamp": r["timestamp"],
            }
            for r in rows
        ]

  @staticmethod
  async def recover_interrupted_runs() -> int:
    """Startup audit: Marks all runs and node runs left in non-terminal states as FAILED (ADR-017)."""
    now_iso = datetime.now(timezone.utc).isoformat()
    error_msg = "Execution was interrupted by application shutdown/restart."

    non_terminal_workflow_states = ("PENDING", "VALIDATING", "QUEUED", "RUNNING")
    non_terminal_node_states = ("PENDING", "READY", "RUNNING", "RETRYING")

    async with get_connection() as db:
      # 1. Query interrupted runs
      async with db.execute(
          f"SELECT id FROM workflow_runs WHERE status IN ({','.join(['?']*len(non_terminal_workflow_states))})",
          non_terminal_workflow_states,
      ) as cursor:
        interrupted_runs = [r["id"] for r in await cursor.fetchall()]

      if not interrupted_runs:
        return 0

      # 2. Mark node runs as FAILED
      await db.execute(
          f"""
          UPDATE node_runs
          SET status = 'FAILED', error = ?, ended_at = ?
          WHERE status IN ({','.join(['?']*len(non_terminal_node_states))})
          """,
          (error_msg, now_iso, *non_terminal_node_states),
      )

      # 3. Mark workflow runs as FAILED
      await db.execute(
          f"""
          UPDATE workflow_runs
          SET status = 'FAILED', error = ?, ended_at = ?
          WHERE status IN ({','.join(['?']*len(non_terminal_workflow_states))})
          """,
          (error_msg, now_iso, *non_terminal_workflow_states),
      )

      # 4. Insert recovery events
      for rid in interrupted_runs:
        evt_id = f"evt_{uuid.uuid4().hex[:12]}"
        await db.execute(
            """
            INSERT INTO execution_events (id, run_id, event_type, node_id, payload, timestamp)
            VALUES (?, ?, 'RUN_FAILED', NULL, ?, ?)
            """,
            (
                evt_id,
                rid,
                json.dumps({"recovery": True, "error": error_msg}),
                now_iso,
            ),
        )

      await db.commit()
      return len(interrupted_runs)
