"""Controlled Python task runner with static AST safety validation and subprocess isolation."""

import ast
import asyncio
import json
import os
import sys
import tempfile
import time
from typing import Any, Dict, List, Set
from engine.runners.base import BaseRunner, RunnerResult, SecurityValidationError

# Strict blocklist of forbidden module imports
FORBIDDEN_MODULES: Set[str] = {
    "os",
    "sys",
    "subprocess",
    "socket",
    "http",
    "urllib",
    "requests",
    "httpx",
    "aiohttp",
    "ctypes",
    "winreg",
    "shutil",
    "importlib",
    "pathlib",
    "pickle",
    "shelve",
    "marshal",
    "posix",
    "nt",
    "pty",
    "multiprocessing",
    "threading",
    "signal",
    "code",
    "codeop",
    "builtins",
    "__builtin__",
    "types",
    "inspect",
    "gc",
    "pkgutil",
    "zipimport",
    "runpy",
    "traceback",
    "linecache",
    "site",
    "codecs",
    "io",
}

# Strict blocklist of forbidden built-in functions & call targets
FORBIDDEN_CALLS: Set[str] = {
    "eval",
    "exec",
    "compile",
    "open",
    "__import__",
    "globals",
    "locals",
    "getattr",
    "setattr",
    "delattr",
    "breakpoint",
    "memoryview",
}

# Strict blocklist of dangerous attribute accesses for sandbox escape
FORBIDDEN_ATTRS: Set[str] = {
    "__dict__",
    "__subclasses__",
    "__bases__",
    "__mro__",
    "__code__",
    "__class__",
    "__builtins__",
    "__globals__",
    "__closure__",
    "co_code",
    "f_globals",
    "f_locals",
    "f_builtins",
}

MAX_OUTPUT_BYTES = 1024 * 1024  # 1 MB limit on subprocess stdout


class PythonSecurityVisitor(ast.NodeVisitor):
  """AST Visitor that validates Python code against security constraints."""

  def __init__(self):
    self.violations: List[str] = []
    self.has_entrypoint: bool = False
    self.target_entrypoint: str = "main"

  def visit_Import(self, node: ast.Import):
    for alias in node.names:
      root_module = alias.name.split(".")[0]
      if root_module in FORBIDDEN_MODULES:
        self.violations.append(
            f"Import of forbidden module '{root_module}' is prohibited."
        )
    self.generic_visit(node)

  def visit_ImportFrom(self, node: ast.ImportFrom):
    if node.module:
      root_module = node.module.split(".")[0]
      if root_module in FORBIDDEN_MODULES:
        self.violations.append(
            f"Import from forbidden module '{root_module}' is prohibited."
        )
    self.generic_visit(node)

  def visit_Call(self, node: ast.Call):
    # Check for direct calls like eval(...) or open(...)
    if isinstance(node.func, ast.Name):
      if node.func.id in FORBIDDEN_CALLS:
        self.violations.append(
            f"Call to prohibited function '{node.func.id}()' is forbidden."
        )
    # Check for calls like builtins.eval(...)
    elif isinstance(node.func, ast.Attribute):
      if node.func.attr in FORBIDDEN_CALLS:
        self.violations.append(
            f"Call to prohibited function '{node.func.attr}()' is forbidden."
        )
    self.generic_visit(node)

  def visit_Attribute(self, node: ast.Attribute):
    if node.attr in FORBIDDEN_ATTRS:
      self.violations.append(
          f"Access to introspection attribute '{node.attr}' is prohibited."
      )
    self.generic_visit(node)

  def visit_FunctionDef(self, node: ast.FunctionDef):
    if node.name == self.target_entrypoint:
      self.has_entrypoint = True
    self.generic_visit(node)


# Harness script executed in isolated child process
_SUBPROCESS_HARNESS = r'''
import sys
import json
import io
import traceback
import time

def run():
    try:
        raw_input = sys.stdin.read()
        if not raw_input:
            print(json.dumps({"success": False, "error": "No input payload received on stdin."}))
            return

        payload = json.loads(raw_input)
        script_code = payload.get("script", "")
        entrypoint_name = payload.get("entrypoint", "main")
        inputs = payload.get("inputs", {})

        # Capture script stdout and stderr
        old_stdout = sys.stdout
        old_stderr = sys.stderr
        captured_stdout = io.StringIO()
        captured_stderr = io.StringIO()
        sys.stdout = captured_stdout
        sys.stderr = captured_stderr

        start_time = time.perf_counter()
        
        # Neutralize dangerous builtins from the real builtins module to prevent import builtins recovery
        import builtins as _real_builtins
        for _f_key in ("open", "eval", "exec", "compile", "getattr", "setattr", "delattr"):
            if hasattr(_real_builtins, _f_key):
                try:
                    delattr(_real_builtins, _f_key)
                except Exception:
                    pass

        # Build restricted scope with single dict for globals & locals
        orig_import = _real_builtins.__import__ if hasattr(_real_builtins, '__import__') else __import__
        forbidden_mods = {
            "os", "sys", "subprocess", "socket", "http", "urllib", "requests", "httpx",
            "aiohttp", "ctypes", "winreg", "shutil", "importlib", "pathlib", "pickle",
            "shelve", "marshal", "posix", "nt", "pty", "multiprocessing", "threading",
            "builtins", "__builtin__", "types", "inspect", "gc", "pkgutil", "zipimport",
            "runpy", "traceback", "linecache", "site", "codecs", "io"
        }
        
        def safe_import(name, globals=None, locals=None, fromlist=(), level=0):
            root = name.split(".")[0]
            if root in forbidden_mods:
                raise ImportError(f"Import of forbidden module '{root}' is blocked at runtime.")
            return orig_import(name, globals, locals, fromlist, level)

        builtin_dict = _real_builtins.__dict__
        safe_builtins = {k: v for k, v in builtin_dict.items() if k not in {
            "eval", "exec", "compile", "open", "globals", "locals", "getattr", "setattr", "delattr"
        }}
        safe_builtins["__import__"] = safe_import
        _real_builtins.__import__ = safe_import

        scope = {"__builtins__": safe_builtins, "__name__": "__main__"}
        exec(script_code, scope, scope)

        if entrypoint_name not in scope or not callable(scope[entrypoint_name]):
            sys.stdout = old_stdout
            sys.stderr = old_stderr
            print(json.dumps({
                "success": False,
                "error": f"Entrypoint function '{entrypoint_name}' was not defined in script.",
                "duration_ms": (time.perf_counter() - start_time) * 1000.0,
            }))
            return

        # Execute entrypoint function
        fn = scope[entrypoint_name]
        result = fn(inputs)

        # Restore stdout/stderr
        sys.stdout = old_stdout
        sys.stderr = old_stderr
        duration_ms = (time.perf_counter() - start_time) * 1000.0

        if result is None:
            result = {}
        elif not isinstance(result, dict):
            result = {"result": result}

        print(json.dumps({
            "success": True,
            "outputs": result,
            "stdout": captured_stdout.getvalue(),
            "stderr": captured_stderr.getvalue(),
            "duration_ms": duration_ms
        }))

    except Exception as e:
        sys.stdout = old_stdout if 'old_stdout' in locals() else sys.__stdout__
        sys.stderr = old_stderr if 'old_stderr' in locals() else sys.__stderr__
        print(json.dumps({
            "success": False,
            "error": f"{type(e).__name__}: {str(e)}",
            "traceback": traceback.format_exc(),
            "stdout": captured_stdout.getvalue() if 'captured_stdout' in locals() else "",
            "stderr": captured_stderr.getvalue() if 'captured_stderr' in locals() else "",
            "duration_ms": (time.perf_counter() - start_time) * 1000.0 if 'start_time' in locals() else 0.0
        }))

if __name__ == "__main__":
    run()
'''


class PythonRunner(BaseRunner):
  """Controlled Python task runner executing in isolated subprocesses."""

  def __init__(self, python_executable: str = sys.executable):
    self.python_executable = python_executable

  def validate_code(self, code: str, entrypoint: str = "main") -> None:
    """Validates code AST and verifies the presence of the entrypoint function.

    Raises:
      SyntaxError: If the code cannot be parsed.
      SecurityValidationError: If forbidden imports, calls, or attributes exist.
    """
    if not code or not code.strip():
      raise ValueError("Script code cannot be empty.")

    try:
      tree = ast.parse(code)
    except SyntaxError as e:
      raise SyntaxError(f"Script syntax error at line {e.lineno}: {e.msg}") from e

    visitor = PythonSecurityVisitor()
    visitor.target_entrypoint = entrypoint
    visitor.visit(tree)

    if visitor.violations:
      raise SecurityValidationError(
          "Security violations detected:\n- " + "\n- ".join(visitor.violations)
      )

    if not visitor.has_entrypoint:
      raise SecurityValidationError(
          f"Missing required entrypoint function 'def {entrypoint}(inputs):' in script."
      )

  async def execute(
      self,
      code: str,
      entrypoint: str = "main",
      inputs: Dict[str, Any] = None,
      timeout_seconds: float = 5.0,
  ) -> RunnerResult:
    """Executes validated Python code in an isolated subprocess with strict timeouts."""
    if inputs is None:
      inputs = {}

    # Validate AST prior to spawning process
    try:
      self.validate_code(code, entrypoint=entrypoint)
    except (SecurityValidationError, SyntaxError, ValueError) as err:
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

    # Prepare scrubbed, minimal environment to prevent token/secret leakage
    sanitized_env = {
        "PATH": os.environ.get("PATH", ""),
        "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
        "TEMP": tempfile.gettempdir(),
        "TMP": tempfile.gettempdir(),
        "PYTHONIOENCODING": "utf-8",
    }

    # Spawn isolated subprocess in temporary directory: python -I (isolated mode, no site packages, no env overrides)
    proc = None
    start_time = time.perf_counter()
    try:
      proc = await asyncio.create_subprocess_exec(
          self.python_executable,
          "-I",
          "-B",
          "-c",
          _SUBPROCESS_HARNESS,
          stdin=asyncio.subprocess.PIPE,
          stdout=asyncio.subprocess.PIPE,
          stderr=asyncio.subprocess.PIPE,
          cwd=tempfile.gettempdir(),
          env=sanitized_env,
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
            error=err_text or "Process exited without producing output.",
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
          error=f"Subprocess runner failed: {type(exc).__name__}: {str(exc)}",
          duration_ms=(time.perf_counter() - start_time) * 1000.0,
      )
