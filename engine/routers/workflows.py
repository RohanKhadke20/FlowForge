"""FlowForge Workflow Management Router."""

from datetime import datetime, timezone
import json
from typing import List
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from engine.auth import verify_session_token
from engine.persistence.db import get_connection
from engine.schemas.workflow import (
    WorkflowCreate,
    WorkflowGraph,
    WorkflowMetadata,
    WorkflowResponse,
    WorkflowUpdate,
)

router = APIRouter(
    prefix="/api/workflows",
    tags=["Workflows"],
    dependencies=[Depends(verify_session_token)],
)


@router.get("", response_model=List[WorkflowMetadata])
async def list_workflows():
  """Lists all active workflows."""
  async with get_connection() as db:
    async with db.execute(
        "SELECT id, name, description, created_at, updated_at, is_archived FROM"
        " workflows WHERE is_archived = 0 ORDER BY updated_at DESC"
    ) as cursor:
      rows = await cursor.fetchall()
      return [
          WorkflowMetadata(
              id=row["id"],
              name=row["name"],
              description=row["description"] or "",
              created_at=row["created_at"],
              updated_at=row["updated_at"],
              is_archived=bool(row["is_archived"]),
          )
          for row in rows
      ]


@router.post(
    "", response_model=WorkflowResponse, status_code=status.HTTP_201_CREATED
)
async def create_workflow(payload: WorkflowCreate):
  """Creates a new workflow and its initial version."""
  workflow_id = f"wf_{uuid.uuid4().hex[:12]}"
  version_id = f"ver_{uuid.uuid4().hex[:12]}"
  now_iso = datetime.now(timezone.utc).isoformat()
  graph = payload.graph or WorkflowGraph()
  graph_json = graph.model_dump_json()

  async with get_connection() as db:
    await db.execute(
        "INSERT INTO workflows (id, name, description, created_at, updated_at,"
        " is_archived) VALUES (?, ?, ?, ?, ?, ?)",
        (workflow_id, payload.name, payload.description, now_iso, now_iso, 0),
    )
    await db.execute(
        "INSERT INTO workflow_versions (id, workflow_id, version_number,"
        " graph_definition, created_at) VALUES (?, ?, ?, ?, ?)",
        (version_id, workflow_id, 1, graph_json, now_iso),
    )
    await db.commit()

  metadata = WorkflowMetadata(
      id=workflow_id,
      name=payload.name,
      description=payload.description or "",
      created_at=now_iso,
      updated_at=now_iso,
      is_archived=False,
  )

  return WorkflowResponse(metadata=metadata, active_version=1, graph=graph)


@router.get("/{workflow_id}", response_model=WorkflowResponse)
async def get_workflow(workflow_id: str):
  """Retrieves a workflow by ID including its latest active graph definition."""
  async with get_connection() as db:
    async with db.execute(
        "SELECT id, name, description, created_at, updated_at, is_archived FROM"
        " workflows WHERE id = ?",
        (workflow_id,),
    ) as cursor:
      wf_row = await cursor.fetchone()

    if not wf_row:
      raise HTTPException(
          status_code=status.HTTP_404_NOT_FOUND,
          detail=f"Workflow '{workflow_id}' not found",
      )

    async with db.execute(
        "SELECT version_number, graph_definition FROM workflow_versions WHERE"
        " workflow_id = ? ORDER BY version_number DESC LIMIT 1",
        (workflow_id,),
    ) as cursor:
      ver_row = await cursor.fetchone()

    metadata = WorkflowMetadata(
        id=wf_row["id"],
        name=wf_row["name"],
        description=wf_row["description"] or "",
        created_at=wf_row["created_at"],
        updated_at=wf_row["updated_at"],
        is_archived=bool(wf_row["is_archived"]),
    )

    if ver_row:
      graph_data = json.loads(ver_row["graph_definition"])
      graph = WorkflowGraph(**graph_data)
      active_ver = ver_row["version_number"]
    else:
      graph = WorkflowGraph()
      active_ver = 1

    return WorkflowResponse(
        metadata=metadata, active_version=active_ver, graph=graph
    )


@router.put("/{workflow_id}", response_model=WorkflowResponse)
async def update_workflow(workflow_id: str, payload: WorkflowUpdate):
  """Updates workflow metadata and appends a new version if graph definition changed."""
  async with get_connection() as db:
    async with db.execute(
        "SELECT id, name, description, created_at, updated_at, is_archived FROM"
        " workflows WHERE id = ?",
        (workflow_id,),
    ) as cursor:
      wf_row = await cursor.fetchone()

    if not wf_row:
      raise HTTPException(
          status_code=status.HTTP_404_NOT_FOUND,
          detail=f"Workflow '{workflow_id}' not found",
      )

    now_iso = datetime.now(timezone.utc).isoformat()
    new_name = payload.name if payload.name is not None else wf_row["name"]
    new_desc = (
        payload.description
        if payload.description is not None
        else wf_row["description"]
    )
    new_archived = (
        int(payload.is_archived)
        if payload.is_archived is not None
        else wf_row["is_archived"]
    )

    await db.execute(
        "UPDATE workflows SET name = ?, description = ?, updated_at = ?,"
        " is_archived = ? WHERE id = ?",
        (new_name, new_desc, now_iso, new_archived, workflow_id),
    )

    async with db.execute(
        "SELECT version_number, graph_definition FROM workflow_versions WHERE"
        " workflow_id = ? ORDER BY version_number DESC LIMIT 1",
        (workflow_id,),
    ) as cursor:
      ver_row = await cursor.fetchone()

    current_ver = ver_row["version_number"] if ver_row else 0
    active_graph = (
        payload.graph
        if payload.graph is not None
        else (
            WorkflowGraph(**json.loads(ver_row["graph_definition"]))
            if ver_row
            else WorkflowGraph()
        )
    )

    if payload.graph is not None:
      new_version_num = current_ver + 1
      ver_id = f"ver_{uuid.uuid4().hex[:12]}"
      await db.execute(
          "INSERT INTO workflow_versions (id, workflow_id, version_number,"
          " graph_definition, created_at) VALUES (?, ?, ?, ?, ?)",
          (
              ver_id,
              workflow_id,
              new_version_num,
              payload.graph.model_dump_json(),
              now_iso,
          ),
      )
      current_ver = new_version_num

    await db.commit()

  metadata = WorkflowMetadata(
      id=workflow_id,
      name=new_name,
      description=new_desc or "",
      created_at=wf_row["created_at"],
      updated_at=now_iso,
      is_archived=bool(new_archived),
  )

  return WorkflowResponse(
      metadata=metadata, active_version=current_ver, graph=active_graph
  )


@router.delete("/{workflow_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_workflow(workflow_id: str):
  """Permanently deletes a workflow and its versions."""
  async with get_connection() as db:
    async with db.execute(
        "DELETE FROM workflows WHERE id = ?", (workflow_id,)
    ) as cursor:
      if cursor.rowcount == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workflow '{workflow_id}' not found",
        )
    await db.commit()
