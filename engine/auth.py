"""FlowForge Authentication and Token Verification."""

from fastapi import Header, HTTPException, status
from engine.config import get_settings


async def verify_session_token(
    x_flowforge_token: str = Header(
        None, description="In-memory session token for local IPC"
    ),
) -> str:
  settings = get_settings()

  # In debug mode without a token set, allow, but warn
  if not settings.auth_token:
    return "unauthenticated"

  if not x_flowforge_token or x_flowforge_token != settings.auth_token:
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Unauthorized: Missing or invalid FlowForge session token",
        headers={"WWW-Authenticate": "ApiKey"},
    )

  return x_flowforge_token
