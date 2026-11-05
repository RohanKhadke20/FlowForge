"""Unit tests for controlled Python task runner and AST safety analysis."""

import pytest
import sys
from engine.runners.python_runner import PythonRunner
from engine.runners.base import SecurityValidationError


@pytest.fixture
def runner():
  return PythonRunner(python_executable=sys.executable)


@pytest.mark.asyncio
async def test_python_runner_happy_path(runner):
  """Verifies successful Python script execution and input/output mapping."""
  code = """
def main(inputs):
    x = inputs.get("x", 0)
    y = inputs.get("y", 0)
    print(f"Adding {x} + {y}")
    return {"sum": x + y, "product": x * y}
"""
  result = await runner.execute(code, entrypoint="main", inputs={"x": 10, "y": 25})
  assert result.success is True
  assert result.outputs == {"sum": 35, "product": 250}
  assert "Adding 10 + 25" in result.stdout
  assert result.error is None
  assert result.duration_ms > 0.0


@pytest.mark.asyncio
async def test_python_runner_custom_entrypoint(runner):
  """Verifies support for custom entrypoint functions."""
  code = """
def helper(val):
    return val * 2

def transform_data(inputs):
    return {"doubled": helper(inputs["val"])}
"""
  result = await runner.execute(code, entrypoint="transform_data", inputs={"val": 21})
  assert result.success is True
  assert result.outputs == {"doubled": 42}


@pytest.mark.asyncio
async def test_python_runner_missing_entrypoint(runner):
  """Verifies error reporting when entrypoint function is missing."""
  code = """
def wrong_name(inputs):
    return {"val": 1}
"""
  result = await runner.execute(code, entrypoint="main", inputs={})
  assert result.success is False
  assert "Missing required entrypoint" in result.error


@pytest.mark.asyncio
async def test_python_runner_syntax_error(runner):
  """Verifies proper error capture on script syntax errors."""
  code = """
def main(inputs):
    this is completely invalid python syntax :::
"""
  result = await runner.execute(code, entrypoint="main", inputs={})
  assert result.success is False
  assert "syntax error" in result.error.lower()


@pytest.mark.asyncio
async def test_python_runner_runtime_exception(runner):
  """Verifies runtime exceptions capture tracebacks cleanly."""
  code = """
def main(inputs):
    return {"fail": 10 / 0}
"""
  result = await runner.execute(code, entrypoint="main", inputs={})
  assert result.success is False
  assert "ZeroDivisionError" in result.error
  assert result.traceback is not None
  assert "ZeroDivisionError: division by zero" in result.traceback


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "forbidden_code, expected_match",
    [
        ("import os\ndef main(inputs):\n    return {}", "forbidden module 'os'"),
        ("import sys\ndef main(inputs):\n    return {}", "forbidden module 'sys'"),
        ("import subprocess\ndef main(inputs):\n    return {}", "forbidden module 'subprocess'"),
        ("import socket\ndef main(inputs):\n    return {}", "forbidden module 'socket'"),
        ("import ctypes\ndef main(inputs):\n    return {}", "forbidden module 'ctypes'"),
        ("from pathlib import Path\ndef main(inputs):\n    return {}", "forbidden module 'pathlib'"),
        ("import urllib.request\ndef main(inputs):\n    return {}", "forbidden module 'urllib'"),
    ],
)
async def test_python_runner_forbidden_imports_rejected(runner, forbidden_code, expected_match):
  """Verifies that imports of dangerous system or networking modules are rejected prior to execution."""
  with pytest.raises(SecurityValidationError) as exc:
    runner.validate_code(forbidden_code)
  assert expected_match in str(exc.value)

  # Also verify runner.execute returns failure
  result = await runner.execute(forbidden_code, entrypoint="main", inputs={})
  assert result.success is False
  assert expected_match in result.error


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "forbidden_call_code, expected_match",
    [
        ("def main(inputs):\n    eval('1+1')\n    return {}", "prohibited function 'eval()'"),
        ("def main(inputs):\n    exec('x = 2')\n    return {}", "prohibited function 'exec()'"),
        ("def main(inputs):\n    open('test.txt', 'w')\n    return {}", "prohibited function 'open()'"),
        ("def main(inputs):\n    __import__('os')\n    return {}", "prohibited function '__import__()'"),
    ],
)
async def test_python_runner_forbidden_calls_rejected(runner, forbidden_call_code, expected_match):
  """Verifies that dynamic evaluation and file open calls are rejected."""
  with pytest.raises(SecurityValidationError) as exc:
    runner.validate_code(forbidden_call_code)
  assert expected_match in str(exc.value)


@pytest.mark.asyncio
async def test_python_runner_forbidden_attributes_rejected(runner):
  """Verifies that introspection attributes used for sandbox escape are rejected."""
  code = """
def main(inputs):
    classes = ().__class__.__bases__[0].__subclasses__()
    return {"classes": str(classes)}
"""
  with pytest.raises(SecurityValidationError) as exc:
    runner.validate_code(code)
  assert "introspection attribute" in str(exc.value)


@pytest.mark.asyncio
async def test_python_runner_timeout_enforcement(runner):
  """Verifies that infinite loops or hanging scripts are terminated at timeout."""
  code = """
def main(inputs):
    x = 0
    while True:
        x += 1
    return {"x": x}
"""
  # Run with short timeout
  result = await runner.execute(code, entrypoint="main", inputs={}, timeout_seconds=0.3)
  assert result.success is False
  assert "timed out after 0.3 seconds" in result.error
