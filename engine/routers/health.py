"""FlowForge Health & System Version Router."""

import sys
from fastapi import APIRouter
from engine import __version__
from engine.config import get_settings

router = APIRouter(tags=["Health & Version"])


@router.get("/health")
async def health_check():
  """Unauthenticated health check probe for process manager readiness."""
  return {
      "status": "healthy",
      "service": "flowforge-backend",
      "version": __version__,
  }


@router.get("/version")
async def get_version():
  """Returns system version metadata."""
  settings = get_settings()
  return {
      "version": __version__,
      "schema_version": "1.0.0",
      "python_version": sys.version,
      "host": settings.host,
      "port": settings.port,
  }
