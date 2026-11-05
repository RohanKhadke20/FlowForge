"""Controlled JavaScript task runner with VM sandboxing and Node.js subprocess isolation."""

import asyncio
import json
import re
import shutil
import time
from typing import Any, Dict, List, Optional, Set
from engine.runners.base import BaseRunner, RunnerResult, SecurityValidationError

FORBIDDEN_JS_TOKENS: List[tuple[re.Pattern, str]] = [
    (re.compile(r"\brequire\s*\("), "Usage of 'require()' is forbidden."),
    (re.compile(r"\bprocess\b"), "Access to 'process' global is forbidden."),
    (re.compile(r"\bchild_process\b"), "Access to 'child_process' is forbidden."),
    (re.compile(r"\bfs\b"), "Access to filesystem module 'fs' is forbidden."),
    (re.compile(r"\bimport\s*\("), "Dynamic import() is forbidden."),
    (re.compile(r"\bimport\s+"), "ES module import statements are forbidden in script snippets."),
    (re.compile(r"\beval\s*\("), "Usage of 'eval()' is forbidden."),
    (re.compile(r"\bFunction\s*\("), "Dynamic Function constructor is forbidden."),
    (re.compile(r"\b__proto__\b"), "Direct access to '__proto__' is forbidden."),
]

MAX_OUTPUT_BYTES = 1024 * 1024  # 1 MB limit on subprocess stdout

# Node.js isolation harness script executed in child process
_NODE_HARNESS_CODE = r'''
const vm = require('node:vm');

let inputBuffer = '';
process.stdin.setEncoding('utf-8');
process.stdin.on('data', chunk => { inputBuffer += chunk; });
process.stdin.on('end', () => {
    const startTime = Date.now();
    const logs = [];
    try {
        if (!inputBuffer.trim()) {
            process.stdout.write(JSON.stringify({ success: false, error: "Empty input payload." }));
            return;
        }

        const payload = JSON.parse(inputBuffer);
        const scriptCode = payload.script || '';
        const entrypoint = payload.entrypoint || 'main';
        const inputs = payload.inputs || {};

        const sandbox = {
            JSON, Math, Date, Object, Array, String, Number, Boolean, RegExp, Map, Set,
            parseInt, parseFloat, isNaN, isFinite,
            console: {
                log: (...args) => logs.push(args.map(a => typeof a === 'object' ? JSON.stringify(a) : String(a)).join(' ')),
                warn: (...args) => logs.push('[WARN] ' + args.join(' ')),
                error: (...args) => logs.push('[ERROR] ' + args.join(' '))
            }
        };
        sandbox.global = sandbox;
        sandbox.globalThis = sandbox;

        const context = vm.createContext(sandbox);
        const script = new vm.Script(scriptCode);
        script.runInContext(context, { timeout: 15000 });

        let fn = null;
        try {
            fn = vm.runInContext(`(typeof ${entrypoint} === 'function' ? ${entrypoint} : null)`, context);
        } catch (e) {
            fn = null;
        }

        if (!fn) {
            process.stdout.write(JSON.stringify({
                success: false,
                error: `Entrypoint function '${entrypoint}' was not defined in script.`,
                stdout: logs.join('\n'),
                duration_ms: Date.now() - startTime
            }));
            return;
        }

        const result = fn(inputs);
        let outputs = {};
        if (result !== undefined && result !== null) {
            if (typeof result === 'object' && !Array.isArray(result)) {
                outputs = result;
            } else {
                outputs = { result };
            }
        }

        process.stdout.write(JSON.stringify({
            success: true,
            outputs,
            stdout: logs.join('\n'),
            duration_ms: Date.now() - startTime
        }));
    } catch (err) {
        process.stdout.write(JSON.stringify({
            success: false,
            error: err.name ? `${err.name}: ${err.message}` : String(err),
            traceback: err.stack || '',
            stdout: logs.join('\n'),
            duration_ms: Date.now() - startTime
        }));
    }
});
'''


class JavaScriptRunner(BaseRunner):
  """Controlled JavaScript task runner executing in isolated Node.js VM subprocesses."""

  def __init__(self, node_executable: Optional[str] = None):
    self.node_executable = node_executable or shutil.which("node") or "node"

  def validate_code(self, code: str, entrypoint: str = "main") -> None:
    """Validates JavaScript source code against security boundaries and checks for entrypoint.

    Raises:
      SecurityValidationError: If forbidden globals, calls, or module imports are present.
      ValueError: If code is empty or missing entrypoint function.
    """
    if not code or not code.strip():
      raise ValueError("Script code cannot be empty.")

    violations = []
    for pattern, message in FORBIDDEN_JS_TOKENS:
      if pattern.search(code):
        violations.append(message)

    if violations:
      raise SecurityValidationError(
          "Security violations detected:\n- " + "\n- ".join(violations)
      )

    # Check for entrypoint definition pattern (e.g. function main(...) or const main = ...)
    entrypoint_pattern = re.compile(
        rf"(function\s+{re.escape(entrypoint)}\b|(?:var|let|const)\s+{re.escape(entrypoint)}\s*=)"
    )
    if not entrypoint_pattern.search(code):
      raise SecurityValidationError(
          f"Missing required entrypoint function '{entrypoint}' in script (e.g. 'function {entrypoint}(inputs) {{ ... }}')."
      )

  async def execute(
      self,
      code: str,
      entrypoint: str = "main",
      inputs: Dict[str, Any] = None,
      timeout_seconds: float = 5.0,
  ) -> RunnerResult:
    """Executes validated JavaScript code in a subprocess Node.js VM context with timeout."""
    if inputs is None:
      inputs = {}

    try:
      self.validate_code(code, entrypoint=entrypoint)
    except (SecurityValidationError, ValueError) as err:
      return RunnerResult(
          success=False,
          error=str(err),
          duration_ms=0.0,
      )

    payload = json.dumps({
        "script": code,
        "entrypoint": entrypoint,
        "inputs": inputs,
    })

    proc = None
    start_time = time.perf_counter()
    try:
      proc = await asyncio.create_subprocess_exec(
          self.node_executable,
          "-e",
          _NODE_HARNESS_CODE,
          stdin=asyncio.subprocess.PIPE,
          stdout=asyncio.subprocess.PIPE,
          stderr=asyncio.subprocess.PIPE,
      )

      stdout_data, stderr_data = await asyncio.wait_for(
          proc.communicate(input=payload.encode("utf-8")),
          timeout=timeout_seconds,
      )

      duration_ms = (time.perf_counter() - start_time) * 1000.0

      if len(stdout_data) > MAX_OUTPUT_BYTES:
        return RunnerResult(
            success=False,
            error=f"Output exceeded maximum size of {MAX_OUTPUT_BYTES} bytes.",
            duration_ms=duration_ms,
        )

      out_text = stdout_data.decode("utf-8", errors="replace").strip()
      if not out_text:
        err_text = stderr_data.decode("utf-8", errors="replace").strip()
        return RunnerResult(
            success=False,
            error=err_text or "Node.js process exited without producing output.",
            duration_ms=duration_ms,
        )

      parsed = json.loads(out_text)
      return RunnerResult(
          success=parsed.get("success", False),
          outputs=parsed.get("outputs", {}),
          stdout=parsed.get("stdout", ""),
          stderr=parsed.get("stderr", "") or stderr_data.decode("utf-8", errors="replace"),
          error=parsed.get("error"),
          traceback=parsed.get("traceback"),
          duration_ms=parsed.get("duration_ms", duration_ms),
      )

    except asyncio.TimeoutError:
      if proc:
        try:
          proc.kill()
          await proc.wait()
        except Exception:
          pass
      return RunnerResult(
          success=False,
          error=f"Execution timed out after {timeout_seconds} seconds.",
          duration_ms=(time.perf_counter() - start_time) * 1000.0,
      )
    except Exception as exc:
      if proc:
        try:
          proc.kill()
          await proc.wait()
        except Exception:
          pass
      return RunnerResult(
          success=False,
          error=f"JavaScript subprocess runner failed: {type(exc).__name__}: {str(exc)}",
          duration_ms=(time.perf_counter() - start_time) * 1000.0,
      )
