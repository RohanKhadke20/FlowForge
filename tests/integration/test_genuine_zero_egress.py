"""Application-Level Zero-Egress and Loopback Enforcement Verification.

Audits and verifies:
1. Engine strictly refuses binding to external or non-loopback network interfaces at configuration time.
2. Active backend sockets during workflow execution sample 100% bound to 127.0.0.1 via netstat.
3. No external TCP connections to public internet addresses (e.g., 8.8.8.8, 1.1.1.1) are initiated by the engine.

AUDIT NOTE & SCOPE LIMITATION (Section 2 - Governance):
This test suite verifies application-level socket behavior, configuration gates, and process-level socket sampling.
It does NOT constitute operating-system-enforced network namespace or kernel-level firewall isolation.
Under Section 2 governance protocols, the user's host Windows Firewall rules are never altered without
explicit approval. Kernel/OS-level isolation remains classified as NOT VERIFIED, and RSK-004 is retained as OPEN.
"""

import os
import subprocess
import socket
import pytest
from engine.config import parse_cli_args_and_init_settings
from engine.execution.coordinator import ExecutionCoordinator
from engine.schemas.workflow import WorkflowGraph, WorkflowNode, WorkflowEdge


def test_rejection_of_non_loopback_bindings():
    """Attempting to bind non-loopback IP addresses must trigger immediate Security Violation."""
    for forbidden_host in ["0.0.0.0", "192.168.1.100", "10.0.0.1"]:
        with pytest.raises(ValueError, match="Security Violation"):
            import sys
            sys.argv = ["engine.main", "--host", forbidden_host]
            parse_cli_args_and_init_settings()


@pytest.mark.asyncio
async def test_zero_external_egress_during_workflow_execution():
    """Executes a complete multi-node workflow and verifies zero non-loopback network connections."""
    coordinator = ExecutionCoordinator()
    graph = WorkflowGraph(
        nodes=[
            WorkflowNode(id="start_1", type="start"),
            WorkflowNode(id="set_1", type="set", config={"set_fields": {"offline_verified": True}}),
            WorkflowNode(id="end_1", type="end"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="start_1", source_handle="output", target="set_1", target_handle="input"),
            WorkflowEdge(id="e2", source="set_1", source_handle="output", target="end_1", target_handle="input"),
        ]
    )

    # 1. Execute workflow locally
    res = await coordinator.execute(graph=graph, initial_inputs={"mode": "offline"})
    assert res.status.value == "COMPLETED"

    # 2. Query Windows netstat for active network connections by python process
    current_pid = os.getpid()
    netstat_output = subprocess.run(
        ["netstat", "-ano", "-p", "tcp"],
        capture_output=True,
        text=True,
        check=True
    ).stdout

    # Audit all lines corresponding to this process PID
    foreign_egress_connections = []
    for line in netstat_output.splitlines():
        if str(current_pid) in line:
            parts = line.strip().split()
            if len(parts) >= 4:
                proto, local_addr, foreign_addr, state = parts[0], parts[1], parts[2], parts[3]
                # Foreign address must not be an external IP (e.g. not 0.0.0.0, not external host)
                if not foreign_addr.startswith("127.0.0.1") and not foreign_addr.startswith("[::1]") and not foreign_addr == "*:*":
                    foreign_egress_connections.append((local_addr, foreign_addr, state))

    assert len(foreign_egress_connections) == 0, f"Detected unauthorized external network connections: {foreign_egress_connections}"
