"""Unit tests for controlled JavaScript task runner and Node.js VM isolation."""

import pytest
from engine.runners.js_runner import JavaScriptRunner
from engine.runners.base import SecurityValidationError


@pytest.fixture
def runner():
  return JavaScriptRunner()


@pytest.mark.asyncio
async def test_js_runner_happy_path(runner):
  """Verifies successful JavaScript execution and input/output mapping."""
  code = """
function main(inputs) {
    const a = inputs.a || 0;
    const b = inputs.b || 0;
    console.log(`Calculating ${a} * ${b}`);
    return {
        product: a * b,
        status: "computed"
    };
}
"""
  result = await runner.execute(code, entrypoint="main", inputs={"a": 6, "b": 7})
  assert result.success is True
  assert result.outputs == {"product": 42, "status": "computed"}
  assert "Calculating 6 * 7" in result.stdout
  assert result.error is None
  assert result.duration_ms > 0.0


@pytest.mark.asyncio
async def test_js_runner_arrow_function_entrypoint(runner):
  """Verifies support for const/let arrow function entrypoints."""
  code = """
const transformData = (inputs) => {
    const list = inputs.items || [];
    return {
        count: list.length,
        upper: list.map(s => s.toUpperCase())
    };
};
"""
  result = await runner.execute(
      code,
      entrypoint="transformData",
      inputs={"items": ["apple", "banana", "cherry"]},
  )
  assert result.success is True
  assert result.outputs["count"] == 3
  assert result.outputs["upper"] == ["APPLE", "BANANA", "CHERRY"]


@pytest.mark.asyncio
async def test_js_runner_missing_entrypoint(runner):
  """Verifies error reporting when entrypoint function is missing."""
  code = """
function notTheRightFunction(inputs) {
    return { ok: true };
}
"""
  result = await runner.execute(code, entrypoint="main", inputs={})
  assert result.success is False
  assert "Missing required entrypoint" in result.error


@pytest.mark.asyncio
async def test_js_runner_syntax_error(runner):
  """Verifies proper error capture on script syntax errors."""
  code = """
function main(inputs) {
    this is completely invalid js syntax %%% &&&
"""
  result = await runner.execute(code, entrypoint="main", inputs={})
  assert result.success is False
  assert "syntaxerror" in result.error.lower() or "unexpected" in result.error.lower()


@pytest.mark.asyncio
async def test_js_runner_runtime_exception(runner):
  """Verifies runtime exceptions capture tracebacks cleanly."""
  code = """
function main(inputs) {
    throw new TypeError("Simulated JavaScript runtime error");
}
"""
  result = await runner.execute(code, entrypoint="main", inputs={})
  assert result.success is False
  assert "TypeError: Simulated JavaScript runtime error" in result.error
  assert result.traceback is not None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "forbidden_code, expected_match",
    [
        ("function main(inputs) { require('fs'); }", "require()"),
        ("function main(inputs) { process.exit(1); }", "process"),
        ("function main(inputs) { const cp = child_process; }", "child_process"),
        ("import fs from 'fs'; function main(inputs) { return {}; }", "import"),
        ("function main(inputs) { eval('1+1'); }", "eval()"),
        ("function main(inputs) { new Function('return 1'); }", "Function"),
        ("function main(inputs) { return inputs.__proto__; }", "__proto__"),
    ],
)
async def test_js_runner_forbidden_tokens_rejected(runner, forbidden_code, expected_match):
  """Verifies that security-sensitive tokens and APIs are rejected prior to execution."""
  with pytest.raises(SecurityValidationError) as exc:
    runner.validate_code(forbidden_code)
  assert expected_match in str(exc.value)

  # Also verify execute returns failure
  result = await runner.execute(forbidden_code, entrypoint="main", inputs={})
  assert result.success is False
  assert expected_match in result.error


@pytest.mark.asyncio
async def test_js_runner_timeout_enforcement(runner):
  """Verifies that infinite loops are terminated at timeout."""
  code = """
function main(inputs) {
    let x = 0;
    while (true) {
        x++;
    }
    return { x };
}
"""
  result = await runner.execute(code, entrypoint="main", inputs={}, timeout_seconds=0.3)
  assert result.success is False
  assert "timed out after 0.3 seconds" in result.error
