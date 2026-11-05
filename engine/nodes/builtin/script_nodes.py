"""Built-in controlled script execution nodes (Python & JavaScript)."""

from typing import Any, Dict, List
from engine.nodes.base import BaseNode, NodeExecutionResult, NodeExecutionStatus
from engine.runners.python_runner import PythonRunner
from engine.runners.js_runner import JavaScriptRunner
from engine.runners.base import SecurityValidationError
from engine.schemas.workflow import PortDefinition, PortType


class PythonScriptNode(BaseNode):
  """Controlled Python execution node handler."""

  def __init__(self, runner: PythonRunner = None):
    self.runner = runner or PythonRunner()

  @property
  def type_name(self) -> str:
    return "python_script"

  @property
  def description(self) -> str:
    return (
        "Executes user-defined Python logic in an isolated subprocess with"
        " static AST safety verification."
    )

  @property
  def input_ports(self) -> List[PortDefinition]:
    return [
        PortDefinition(
            name="input",
            port_type=PortType.ANY,
            description="Payload passed as input dictionary to main(inputs)",
            required=False,
        )
    ]

  @property
  def output_ports(self) -> List[PortDefinition]:
    return [
        PortDefinition(
            name="output",
            port_type=PortType.ANY,
            description="Dictionary returned by main(inputs)",
            required=True,
        )
    ]

  def validate_config(self, config: Dict[str, Any]) -> List[str]:
    errors = []
    code = config.get("code")
    if not code or not isinstance(code, str) or not code.strip():
      errors.append("Configuration field 'code' is required and must not be empty.")
      return errors

    entrypoint = config.get("entrypoint", "main")
    if not isinstance(entrypoint, str) or not entrypoint.strip():
      errors.append("Configuration field 'entrypoint' must be a valid identifier string.")
      return errors

    timeout = config.get("timeout_seconds", 5.0)
    try:
      timeout_val = float(timeout)
      if timeout_val <= 0 or timeout_val > 60:
        errors.append("Configuration 'timeout_seconds' must be between 0.1 and 60.0.")
    except (ValueError, TypeError):
      errors.append("Configuration 'timeout_seconds' must be a numeric value.")

    # Validate AST
    try:
      self.runner.validate_code(code, entrypoint=entrypoint)
    except (SecurityValidationError, SyntaxError, ValueError) as err:
      errors.append(f"Script validation error: {str(err)}")

    return errors

  async def execute(
      self, inputs: Dict[str, Any], config: Dict[str, Any], context: Any
  ) -> NodeExecutionResult:
    code = config.get("code", "")
    entrypoint = config.get("entrypoint", "main")
    timeout = float(config.get("timeout_seconds", 5.0))

    result = await self.runner.execute(
        code=code,
        entrypoint=entrypoint,
        inputs=inputs,
        timeout_seconds=timeout,
    )

    if result.success:
      # If result outputs already has 'output' key, use it; else pack outputs
      outputs = result.outputs
      if "output" not in outputs and "result" in outputs:
        outputs = {"output": outputs["result"], **outputs}
      elif "output" not in outputs:
        outputs = {"output": outputs, **outputs}

      return NodeExecutionResult(
          status=NodeExecutionStatus.COMPLETED,
          outputs=outputs,
          execution_metadata={
              "stdout": result.stdout,
              "stderr": result.stderr,
              "duration_ms": result.duration_ms,
          },
      )
    else:
      return NodeExecutionResult(
          status=NodeExecutionStatus.FAILED,
          error_message=result.error or "Python script execution failed.",
          execution_metadata={
              "stdout": result.stdout,
              "stderr": result.stderr,
              "traceback": result.traceback,
              "duration_ms": result.duration_ms,
          },
      )


class JavaScriptScriptNode(BaseNode):
  """Controlled JavaScript execution node handler."""

  def __init__(self, runner: JavaScriptRunner = None):
    self.runner = runner or JavaScriptRunner()

  @property
  def type_name(self) -> str:
    return "javascript_script"

  @property
  def description(self) -> str:
    return (
        "Executes user-defined JavaScript logic in an isolated Node.js VM"
        " context."
    )

  @property
  def input_ports(self) -> List[PortDefinition]:
    return [
        PortDefinition(
            name="input",
            port_type=PortType.ANY,
            description="Payload passed as input object to main(inputs)",
            required=False,
        )
    ]

  @property
  def output_ports(self) -> List[PortDefinition]:
    return [
        PortDefinition(
            name="output",
            port_type=PortType.ANY,
            description="Object returned by main(inputs)",
            required=True,
        )
    ]

  def validate_config(self, config: Dict[str, Any]) -> List[str]:
    errors = []
    code = config.get("code")
    if not code or not isinstance(code, str) or not code.strip():
      errors.append("Configuration field 'code' is required and must not be empty.")
      return errors

    entrypoint = config.get("entrypoint", "main")
    if not isinstance(entrypoint, str) or not entrypoint.strip():
      errors.append("Configuration field 'entrypoint' must be a valid identifier string.")
      return errors

    timeout = config.get("timeout_seconds", 5.0)
    try:
      timeout_val = float(timeout)
      if timeout_val <= 0 or timeout_val > 60:
        errors.append("Configuration 'timeout_seconds' must be between 0.1 and 60.0.")
    except (ValueError, TypeError):
      errors.append("Configuration 'timeout_seconds' must be a numeric value.")

    # Validate JavaScript safety
    try:
      self.runner.validate_code(code, entrypoint=entrypoint)
    except (SecurityValidationError, ValueError) as err:
      errors.append(f"JavaScript validation error: {str(err)}")

    return errors

  async def execute(
      self, inputs: Dict[str, Any], config: Dict[str, Any], context: Any
  ) -> NodeExecutionResult:
    code = config.get("code", "")
    entrypoint = config.get("entrypoint", "main")
    timeout = float(config.get("timeout_seconds", 5.0))

    result = await self.runner.execute(
        code=code,
        entrypoint=entrypoint,
        inputs=inputs,
        timeout_seconds=timeout,
    )

    if result.success:
      outputs = result.outputs
      if "output" not in outputs and "result" in outputs:
        outputs = {"output": outputs["result"], **outputs}
      elif "output" not in outputs:
        outputs = {"output": outputs, **outputs}

      return NodeExecutionResult(
          status=NodeExecutionStatus.COMPLETED,
          outputs=outputs,
          execution_metadata={
              "stdout": result.stdout,
              "stderr": result.stderr,
              "duration_ms": result.duration_ms,
          },
      )
    else:
      return NodeExecutionResult(
          status=NodeExecutionStatus.FAILED,
          error_message=result.error or "JavaScript script execution failed.",
          execution_metadata={
              "stdout": result.stdout,
              "stderr": result.stderr,
              "traceback": result.traceback,
              "duration_ms": result.duration_ms,
          },
      )
