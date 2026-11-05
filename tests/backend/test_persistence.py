"""Tests for SQLite Persistence and Migrations."""

import pytest
from engine.persistence.db import init_db, get_connection
from engine.schemas.workflow import WorkflowCreate, WorkflowGraph, WorkflowNode, NodePosition

@pytest.mark.asyncio
async def test_database_initialization_and_migrations(tmp_path):
    db_file = str(tmp_path / "test_flowforge.db")
    await init_db(db_file)

    async with get_connection() as db:
        # Verify schema_migrations table
        async with db.execute("SELECT version FROM schema_migrations") as cursor:
            rows = await cursor.fetchall()
            assert len(rows) >= 1
            assert rows[0][0] == 1

        # Verify workflows table exists
        async with db.execute("SELECT count(*) FROM workflows") as cursor:
            row = await cursor.fetchone()
            assert row[0] == 0

        # Verify integrity check passes
        async with db.execute("PRAGMA integrity_check;") as cursor:
            row = await cursor.fetchone()
            assert row[0] == "ok"

@pytest.mark.asyncio
async def test_workflow_persistence_crud(tmp_path):
    db_file = str(tmp_path / "test_crud.db")
    await init_db(db_file)

    async with get_connection() as db:
        # Insert workflow
        await db.execute(
            "INSERT INTO workflows (id, name, description, created_at, updated_at, is_archived) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            ("wf_1", "Test Pipeline", "A sample test workflow", "2026-10-31T00:00:00Z", "2026-10-31T00:00:00Z", 0)
        )
        # Insert version
        await db.execute(
            "INSERT INTO workflow_versions (id, workflow_id, version_number, graph_definition, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            ("ver_1", "wf_1", 1, '{"schema_version": "1.0.0", "nodes": [], "edges": []}', "2026-10-31T00:00:00Z")
        )
        await db.commit()

        # Query workflow
        async with db.execute("SELECT name FROM workflows WHERE id = ?", ("wf_1",)) as cursor:
            row = await cursor.fetchone()
            assert row["name"] == "Test Pipeline"

        # Verify cascade delete
        await db.execute("DELETE FROM workflows WHERE id = ?", ("wf_1",))
        await db.commit()

        async with db.execute("SELECT count(*) FROM workflow_versions WHERE workflow_id = ?", ("wf_1",)) as cursor:
            row = await cursor.fetchone()
            assert row[0] == 0
