"""REST API router for plugins and script validation."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from engine.auth import verify_session_token
from engine.plugins.registry import default_plugin_registry
from engine.plugins.manifest import PluginManifest
from engine.runners.python_runner import PythonRunner
from engine.runners.js_runner import JavaScriptRunner
from engine.runners.base import SecurityValidationError

router = APIRouter(tags=["Plugins & Script Execution"])


class ValidateScriptRequest(BaseModel):
  language: str = Field(..., description="Script language: 'python' or 'javascript'")
  code: str = Field(..., description="Source code text to validate")
  entrypoint: str = Field(default="main", description="Target entrypoint function name")


class ValidateScriptResponse(BaseModel):
  valid: bool
  errors: List[str] = Field(default_factory=list)


@router.get(
    "/api/plugins",
    response_model=List[PluginManifest],
    dependencies=[Depends(verify_session_token)],
)
async def list_plugins():
  """Returns all registered node plugin manifests available in the system."""
  return default_plugin_registry.list_manifests()


@router.post(
    "/api/runners/validate",
    response_model=ValidateScriptResponse,
    dependencies=[Depends(verify_session_token)],
)
async def validate_script(req: ValidateScriptRequest):
  """Validates script code syntax and security constraints without executing it."""
  lang = req.language.lower().strip()
  errors = []

  if lang == "python":
    runner = PythonRunner()
    try:
      runner.validate_code(req.code, entrypoint=req.entrypoint)
    except (SecurityValidationError, SyntaxError, ValueError) as err:
      errors.append(str(err))
  elif lang in ("javascript", "js"):
    runner = JavaScriptRunner()
    try:
      runner.validate_code(req.code, entrypoint=req.entrypoint)
    except (SecurityValidationError, ValueError) as err:
      errors.append(str(err))
  else:
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Unsupported language '{req.language}'. Supported: 'python', 'javascript'.",
    )

  return ValidateScriptResponse(
      valid=len(errors) == 0,
      errors=errors,
  )
