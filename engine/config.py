"""FlowForge Configuration Management."""

import argparse
import os
import secrets
from typing import Optional
from pydantic import BaseModel, Field


class Settings(BaseModel):
  host: str = Field(
      default="127.0.0.1", description="Strict local loopback binding only"
  )
  port: int = Field(default=8008, description="Server port")
  auth_token: str = Field(
      default_factory=lambda: secrets.token_hex(32),
      description="Session authentication token",
  )
  db_path: str = Field(
      default="flowforge.db", description="Path to SQLite database"
  )
  debug: bool = Field(default=False, description="Debug mode flag")


_settings: Optional[Settings] = None


def get_settings() -> Settings:
  global _settings
  if _settings is None:
    _settings = Settings()
  return _settings


def parse_cli_args_and_init_settings() -> Settings:
  global _settings
  parser = argparse.ArgumentParser(description="FlowForge Execution Backend")
  parser.add_argument(
      "--host",
      type=str,
      default=os.getenv("FLOWFORGE_HOST", "127.0.0.1"),
      help="Host to bind to (must be 127.0.0.1)",
  )
  parser.add_argument(
      "--port",
      type=int,
      default=int(os.getenv("FLOWFORGE_PORT", "8008")),
      help="Port to listen on",
  )
  parser.add_argument(
      "--token",
      type=str,
      default=os.getenv("FLOWFORGE_AUTH_TOKEN"),
      help="In-memory authentication token",
  )
  parser.add_argument(
      "--db-path",
      type=str,
      default=os.getenv("FLOWFORGE_DB_PATH", "flowforge.db"),
      help="Path to SQLite database file",
  )
  parser.add_argument(
      "--debug", action="store_true", help="Enable debug logging"
  )

  args, _ = parser.parse_known_args()

  # Enforce zero-cloud / loopback only
  if args.host not in ("127.0.0.1", "localhost"):
    raise ValueError(
        f"Security Violation: FlowForge cannot bind to non-loopback host"
        f" '{args.host}'. Only 127.0.0.1 is permitted."
    )

  token = args.token or secrets.token_hex(32)

  _settings = Settings(
      host=args.host,
      port=args.port,
      auth_token=token,
      db_path=args.db_path,
      debug=args.debug,
  )
  return _settings
