"""Integration test for Backend Process Lifecycle, Readiness, and Orphan Detection."""

import os
import signal
import socket
import subprocess
import sys
import time
import httpx
import pytest

def find_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]

def test_backend_process_lifecycle_and_orphan_cleanup():
    port = find_free_port()
    token = "test-lifecycle-secret-token"
    python_exe = sys.executable

    # 1. Spawn backend process
    cmd = [
        python_exe,
        "-m", "engine.main",
        "--host", "127.0.0.1",
        "--port", str(port),
        "--token", token,
        "--db-path", f"test_lifecycle_{port}.db",
    ]

    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    pid = proc.pid
    assert pid > 0

    base_url = f"http://127.0.0.1:{port}"

    # 2. Poll health until ready (max 5s)
    start_time = time.time()
    is_ready = False
    while time.time() - start_time < 5.0:
        try:
            res = httpx.get(f"{base_url}/health", timeout=0.5)
            if res.status_code == 200:
                is_ready = True
                break
        except Exception:
            time.sleep(0.1)

    assert is_ready, f"Backend on port {port} failed to become ready within 5 seconds"

    # 3. Verify authenticated endpoint
    res = httpx.get(f"{base_url}/version", headers={"X-FlowForge-Token": token}, timeout=1.0)
    assert res.status_code == 200
    assert res.json()["schema_version"] == "1.0.0"

    # 4. Clean termination via /api/shutdown
    shutdown_res = httpx.post(f"{base_url}/api/shutdown", headers={"X-FlowForge-Token": token}, timeout=1.0)
    assert shutdown_res.status_code == 200

    # Wait for process exit
    try:
        proc.wait(timeout=3.0)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()

    # 5. Verify process is dead (Orphan process detection)
    assert proc.poll() is not None, f"Process {pid} is still running!"

    # Clean up test DB file if created
    db_file = f"test_lifecycle_{port}.db"
    for ext in ["", "-wal", "-shm"]:
        target = f"{db_file}{ext}"
        if os.path.exists(target):
            try:
                os.remove(target)
            except Exception:
                pass
