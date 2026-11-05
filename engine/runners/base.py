"""Base interface and schemas for controlled code runners."""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class SecurityValidationError(ValueError):
  """Raised when user-supplied code violates security boundaries or AST constraints."""
  pass


class RunnerResult(BaseModel):
  """Structured result returned by code execution runners."""
  success: bool
  outputs: Dict[str, Any] = Field(default_factory=dict)
  stdout: str = ""
  stderr: str = ""
  error: Optional[str] = None
  traceback: Optional[str] = None
  duration_ms: float = 0.0


class BaseRunner(ABC):
  """Abstract base class for language task runners."""

  @abstractmethod
  async def execute(
      self,
      code: str,
      entrypoint: str,
      inputs: Dict[str, Any],
      timeout_seconds: float = 5.0,
  ) -> RunnerResult:
    """Executes code in an isolated subprocess with timeout and resource boundaries."""
    pass

  @abstractmethod
  def validate_code(self, code: str) -> None:
    """Performs static syntax and security checks before execution.

    Raises:
      SecurityValidationError: If prohibited language features or modules are detected.
      SyntaxError: If the code is syntactically invalid.
    """
    pass
