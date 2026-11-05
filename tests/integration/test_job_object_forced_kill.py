"""Stage 2 Security & Process Verification: Forced Parent Termination Test.

Proves that:
When the native desktop parent host (flowforge.exe) is brutally killed via taskkill /F /PID,
the Windows NT kernel automatically terminates the child Python backend process via the Win32
Job Object (JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE), leaving ZERO surviving orphan processes.
"""

import os
import re
import subprocess
import time
import httpx
import pytest


def find_backend_child_process(parent_pid):
    """Finds child python process spawned by flowforge host."""
    cmd = [
        "powershell",
        "-NoProfile",
        "-Command",
        f"Get-CimInstance Win32_Process -Filter \"Name = 'python.exe' and ParentProcessId = {parent_pid}\" | Select-Object ProcessId, CommandLine | ConvertTo-Json"
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=3.0)
    output = res.stdout.strip()
    if not output:
        return None, None

    import json
    data = json.loads(output)
    if isinstance(data, list):
        data = data[0]

    pid = data.get("ProcessId")
    cmdline = data.get("CommandLine", "")
    port_match = re.search(r"--port\s+(\d+)", cmdline)
    port = int(port_match.group(1)) if port_match else None
    return pid, port


def test_forced_parent_termination_cleans_up_child():
    exe_path = os.path.join("src-tauri", "target", "debug", "flowforge.exe")
    assert os.path.exists(exe_path), f"Native binary not found at {exe_path}"

    # 1. Launch native desktop executable
    proc = subprocess.Popen(
        [exe_path],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    parent_pid = proc.pid
    assert parent_pid > 0

    # 2. Wait for backend to spawn and become ready
    child_pid = None
    port = None
    start_wait = time.time()
    ready = False

    while time.time() - start_wait < 8.0:
        c_pid, b_port = find_backend_child_process(parent_pid)
        if c_pid and b_port:
            child_pid = c_pid
            port = b_port
            try:
                res = httpx.get(f"http://127.0.0.1:{port}/health", timeout=0.5)
                if res.status_code == 200:
                    ready = True
                    break
            except Exception:
                pass
        time.sleep(0.2)

    assert ready is True, "Backend failed to become ready"
    assert child_pid is not None

    # 3. Forcibly kill ONLY the parent process (without /T process tree flag)
    # This simulates a hard crash or Task Manager 'End Process' on the parent
    kill_res = subprocess.run(
        ["taskkill", "/F", "/PID", str(parent_pid)],
        capture_output=True,
        text=True
    )
    assert kill_res.returncode == 0, f"Failed to kill parent process: {kill_res.stderr}"

    # 4. Wait brief interval for Windows Kernel Job Object to cascade kill
    time.sleep(0.5)

    # 5. Verify child process is dead
    check = subprocess.run(
        ["powershell", "-NoProfile", "-Command", f"Get-Process -Id {child_pid} -ErrorAction SilentlyContinue"],
        capture_output=True,
        text=True
    )
    is_alive = bool(check.stdout.strip())
    assert is_alive is False, f"Job Object failure: Child python process {child_pid} remained orphaned after forced parent kill!"
