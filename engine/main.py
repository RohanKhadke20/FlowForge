"""FlowForge Backend Application Entry Point."""

import asyncio
from contextlib import asynccontextmanager
import logging
import os
import sys
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
import uvicorn
from engine.config import get_settings, parse_cli_args_and_init_settings
from engine.persistence.db import init_db
from engine.routers import health, workflows, runs, plugins
from engine.events.bus import default_event_bus
from engine.persistence.runs import RunRepository

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("flowforge.backend")


@asynccontextmanager
async def lifespan(app: FastAPI):
  """Application lifecycle context manager."""
  settings = get_settings()
  logger.info(
      "Starting FlowForge Backend on"
      f" http://{settings.host}:{settings.port}..."
  )
  logger.info(f"Using database: {settings.db_path}")

  # Initialize SQLite database and run migrations
  await init_db(settings.db_path)
  logger.info("Database initialized successfully.")

  # Hook event bus to SQLite persistence
  default_event_bus.register_persistence_hook(
      lambda evt: RunRepository.record_event(
          run_id=evt.run_id,
          event_type=evt.event_type.value,
          node_id=evt.node_id,
          payload=evt.payload,
          timestamp=evt.timestamp,
      )
  )

  yield

  logger.info("Shutting down FlowForge Backend cleanly...")


def create_app() -> FastAPI:
  settings = get_settings()

  app = FastAPI(
      title="FlowForge Core API",
      description="Local-First Deterministic Workflow Automation Platform",
      version="0.1.0",
      lifespan=lifespan,
  )

  # Restrictive Trusted Host Middleware: Prevent DNS rebinding attacks
  app.add_middleware(
      TrustedHostMiddleware,
      allowed_hosts=["127.0.0.1", "localhost", "testserver", "test", "*.localhost"],
  )

  # Restrictive CORS: Localhost and Tauri only
  app.add_middleware(
      CORSMiddleware,
      allow_origins=[
          "http://localhost:*",
          "http://127.0.0.1:*",
          "tauri://localhost",
      ],
      allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
      allow_credentials=True,
      allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
      allow_headers=["*"],
  )

  # Include routers
  app.include_router(health.router)
  app.include_router(workflows.router)
  app.include_router(runs.router)
  app.include_router(plugins.router)

  @app.post("/api/shutdown")
  async def shutdown_server():
    """Endpoint allowing the parent desktop process to request clean termination."""
    logger.info("Clean shutdown requested by parent process.")
    # Schedule exit
    loop = asyncio.get_running_loop()
    loop.call_later(0.5, sys.exit, 0)
    return {"message": "Shutting down"}

  return app


app = create_app()

if __name__ == "__main__":
  settings = parse_cli_args_and_init_settings()
  logger.info(
      f"Running FlowForge engine on http://{settings.host}:{settings.port}"
  )
  uvicorn.run(app, host=settings.host, port=settings.port, log_level="info")
