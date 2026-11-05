"""FlowForge SQLite Database Persistence Manager."""

from contextlib import asynccontextmanager
from datetime import datetime, timezone
import logging
import os
from pathlib import Path
from typing import AsyncGenerator
import aiosqlite

logger = logging.getLogger("flowforge.persistence")

_DB_PATH: str = "flowforge.db"


def set_db_path(path: str) -> None:
  global _DB_PATH
  _DB_PATH = path


def get_db_path() -> str:
  return _DB_PATH


@asynccontextmanager
async def get_connection() -> AsyncGenerator[aiosqlite.Connection, None]:
  """Provides an async connection with foreign keys and busy timeout configured."""
  db_path = get_db_path()
  # Ensure parent directory exists if path contains directories
  parent = os.path.dirname(db_path)
  if parent and not os.path.exists(parent):
    os.makedirs(parent, exist_ok=True)

  async with aiosqlite.connect(db_path) as db:
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA foreign_keys = ON;")
    await db.execute("PRAGMA busy_timeout = 10000;")
    yield db


async def init_db(db_path: str = "flowforge.db") -> None:
  """Initializes the SQLite database, runs migrations, and checks integrity."""
  set_db_path(db_path)
  logger.info(f"Initializing database at: {db_path}")

  async with get_connection() as db:
    # Check integrity
    async with db.execute("PRAGMA integrity_check;") as cursor:
      row = await cursor.fetchone()
      if row and row[0] != "ok":
        raise RuntimeError(f"Database integrity check failed: {row[0]}")

    # Ensure migrations tracking table exists
    await db.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL
            );
        """)
    await db.commit()

    # Find and execute migration files
    migrations_dir = Path(__file__).parent / "migrations"
    if migrations_dir.exists():
      migration_files = sorted(migrations_dir.glob("*.sql"))
      for file in migration_files:
        version_str = file.stem.split("_")[0]
        try:
          version = int(version_str)
        except ValueError:
          continue

        async with db.execute(
            "SELECT version FROM schema_migrations WHERE version = ?",
            (version,),
        ) as cursor:
          already_applied = await cursor.fetchone()

        if not already_applied:
          logger.info(f"Applying migration: {file.name}")
          script = file.read_text(encoding="utf-8")
          await db.executescript(script)
          now_iso = datetime.now(timezone.utc).isoformat()
          await db.execute(
              "INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)",
              (version, now_iso),
          )
          await db.commit()

    # ADR-017: Run startup audit to recover any runs left in non-terminal states
    from engine.persistence.runs import RunRepository
    recovered_count = await RunRepository.recover_interrupted_runs()
    if recovered_count > 0:
      logger.info(
          f"Startup recovery: Cleared {recovered_count} interrupted runs from"
          " previous shutdown (ADR-017)."
      )

    logger.info("Database initialization and migrations completed successfully.")
