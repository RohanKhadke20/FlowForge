"""Independent Verification Test: 3-Cycle Native Runtime Startup, Communication, and Clean Termination."""

import os
import re
import subprocess
import time
import httpx

def find_backend_child_process(parent_pid):
    """Find child python process spawned by FlowForge host."""
    try:
        cmd = [
            "powershell",
            "-NoProfile",
            "-Command",
            f"Get-CimInstance Win32_Process -Filter \"Name = 'python.exe' and ParentProcessId = {parent_pid}\" | Select-Object ProcessId, CommandLine | ConvertTo-Json"
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=3.0)
        output = res.stdout.strip()
        if not output:
            return None, None, None

        import json
        data = json.loads(output)
        # Handle single object vs list
        if isinstance(data, list):
            data = data[0]

        pid = data.get("ProcessId")
        cmdline = data.get("CommandLine", "")

        port_match = re.search(r"--port\s+(\d+)", cmdline)
        token_match = re.search(r"--token\s+([a-f0-9]+)", cmdline)

        port = int(port_match.group(1)) if port_match else None
        token = token_match.group(1) if token_match else None

        return pid, port, token
    except Exception:
        return None, None, None

def test_native_runtime_three_cycles():
    exe_path = os.path.join("src-tauri", "target", "debug", "flowforge.exe")
    assert os.path.exists(exe_path), f"Native binary not found at {exe_path}"

    cycles = []

    for cycle_num in range(1, 4):
        print(f"\n==================== Cycle {cycle_num}/3 ====================")
        t0 = time.time()

        # 1. Spawn native desktop executable
        proc = subprocess.Popen(
            [exe_path],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        flowforge_pid = proc.pid
        assert flowforge_pid > 0
        print(f"Cycle {cycle_num}: Launched flowforge.exe (PID {flowforge_pid})")

        # 2. Poll for backend readiness
        backend_port = None
        backend_token = None
        python_pid = None
        ready = False
        start_wait = time.time()

        while time.time() - start_wait < 10.0:
            ppid, port, token = find_backend_child_process(flowforge_pid)
            if ppid and port and token:
                python_pid = ppid
                backend_port = port
                backend_token = token
                try:
                    res = httpx.get(f"http://127.0.0.1:{backend_port}/health", timeout=1.0)
                    if res.status_code == 200 and res.json().get("status") == "healthy":
                        ready = True
                        break
                except Exception:
                    pass
            time.sleep(0.3)

        t_startup = time.time() - t0
        assert ready, f"Cycle {cycle_num}: Backend failed to reach ready state within 10s"
        assert backend_port is not None
        assert backend_token is not None
        assert python_pid is not None

        print(f"Cycle {cycle_num}: Backend online on port {backend_port} (PID {python_pid}) in {t_startup:.2f}s")

        # 3. Verify communication: Health & Version
        health_res = httpx.get(f"http://127.0.0.1:{backend_port}/health", timeout=1.0)
        assert health_res.status_code == 200
        assert health_res.json()["status"] == "healthy"
        assert health_res.json()["service"] == "flowforge-backend"

        version_res = httpx.get(f"http://127.0.0.1:{backend_port}/version", timeout=1.0)
        assert version_res.status_code == 200
        assert version_res.json()["version"] == "0.1.0"

        # 4. Verify authenticated API communication with session token
        auth_res = httpx.get(
            f"http://127.0.0.1:{backend_port}/api/workflows",
            headers={"X-FlowForge-Token": backend_token},
            timeout=1.0
        )
        assert auth_res.status_code == 200
        assert isinstance(auth_res.json(), list)

        # 5. Verify security: Unauthenticated request rejected
        unauth_res = httpx.get(
            f"http://127.0.0.1:{backend_port}/api/workflows",
            headers={"X-FlowForge-Token": "invalid-token"},
            timeout=1.0
        )
        assert unauth_res.status_code == 401

        # 6. Terminate the desktop application normally
        t_close_start = time.time()
        proc.terminate()
        try:
            proc.wait(timeout=5.0)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()

        # 7. Verify backend process also terminated (zero orphans)
        time.sleep(0.5)
        alive = True
        try:
            check = subprocess.run(
                ["powershell", "-NoProfile", "-Command", f"Get-Process -Id {python_pid} -ErrorAction SilentlyContinue"],
                capture_output=True,
                text=True
            )
            if not check.stdout.strip():
                alive = False
        except Exception:
            alive = False

        t_shutdown = time.time() - t_close_start
        print(f"Cycle {cycle_num}: Shutdown completed in {t_shutdown:.2f}s. Python PID {python_pid} alive: {alive}")
        assert not alive, f"Cycle {cycle_num}: Orphaned Python backend process detected with PID {python_pid}!"

        # Allow WebView2 directory locks to release before next cycle
        time.sleep(1.0)

        cycles.append({
            "cycle": cycle_num,
            "flowforge_pid": flowforge_pid,
            "backend_pid": python_pid,
            "port": backend_port,
            "startup_secs": round(t_startup, 2),
            "shutdown_secs": round(t_shutdown, 2),
            "orphans": 0,
            "auth_verified": True,
            "status": "PASS"
        })

    print("\n==================== 3-CYCLE NATIVE RUNTIME GATE REPORT ====================")
    for c in cycles:
        print(f"Cycle {c['cycle']}: Port={c['port']} | HostPID={c['flowforge_pid']} | BackendPID={c['backend_pid']} | Startup={c['startup_secs']}s | Shutdown={c['shutdown_secs']}s | Orphans={c['orphans']} | Status={c['status']}")

    assert len(cycles) == 3
