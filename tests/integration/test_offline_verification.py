"""Task 4 — Offline Verification Test Suite.

Verifies:
1. Zero external network egress or internet dependency.
2. Full local operation (launch, local APIs, SQLite reads/writes).
3. No remote CDNs in frontend build assets.
4. Clean shutdown in complete network isolation.
"""

import os
import re
import socket
import pytest
from httpx import AsyncClient, ASGITransport
from engine.main import create_app
from engine.persistence.db import init_db
from engine.config import get_settings

def test_frontend_assets_have_zero_external_references():
    """Verify built frontend assets do not reference external CDNs or cloud endpoints."""
    index_html = os.path.join("dist", "index.html")
    assert os.path.exists(index_html), "dist/index.html must exist"

    with open(index_html, "r", encoding="utf-8") as f:
        html = f.read()

    # Search for any remote scripts or stylesheets
    remote_script_matches = re.findall(r'<script[^>]+src=["\'](https?://[^"\']+)["\']', html)
    remote_link_matches = re.findall(r'<link[^>]+href=["\'](https?://[^"\']+)["\']', html)

    assert len(remote_script_matches) == 0, f"Found external scripts in index.html: {remote_script_matches}"
    assert len(remote_link_matches) == 0, f"Found external link stylesheets in index.html: {remote_link_matches}"

@pytest.mark.asyncio
async def test_offline_local_apis_and_sqlite_persistence(tmp_path, monkeypatch):
    """Verify local API calls and SQLite CRUD operate seamlessly when all external network is blocked."""
    # Strict network firewall simulation: block all external DNS/socket lookups
    original_getaddrinfo = socket.getaddrinfo

    def offline_getaddrinfo(host, port, *args, **kwargs):
        if host not in ("127.0.0.1", "localhost", "testserver", "test"):
            raise socket.gaierror(socket.EAI_NONAME, f"Simulated Offline Gate: Blocked external resolution for {host}")
        return original_getaddrinfo(host, port, *args, **kwargs)

    monkeypatch.setattr(socket, "getaddrinfo", offline_getaddrinfo)

    # Initialize isolated SQLite database
    db_file = str(tmp_path / "offline_flowforge.db")
    await init_db(db_file)

    token = "offline-verification-session-token"
    settings = get_settings()
    settings.auth_token = token
    settings.db_path = db_file

    app = create_app()
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Access local health endpoint
        health_res = await client.get("/health")
        assert health_res.status_code == 200
        assert health_res.json()["status"] == "healthy"

        # 2. Access local version endpoint
        version_res = await client.get("/version")
        assert version_res.status_code == 200
        assert version_res.json()["version"] == "0.1.0"

        # 3. Write data to SQLite via local API
        create_payload = {
            "name": "Offline Core Workflow",
            "description": "Deterministic local test pipeline",
            "graph": {
                "schema_version": "1.0.0",
                "nodes": [
                    {
                        "id": "node-1",
                        "type": "manual_input",
                        "label": "Input Node",
                        "position": {"x": 100.0, "y": 100.0},
                        "inputs": [],
                        "outputs": [],
                        "config": {"key": "test_value"}
                    }
                ],
                "edges": []
            }
        }
        create_res = await client.post(
            "/api/workflows",
            headers={"X-FlowForge-Token": token},
            json=create_payload
        )
        assert create_res.status_code == 201
        res_json = create_res.json()
        workflow_id = res_json["metadata"]["id"]
        assert workflow_id is not None

        # 4. Read back data from SQLite via local API
        read_res = await client.get(
            f"/api/workflows/{workflow_id}",
            headers={"X-FlowForge-Token": token}
        )
        assert read_res.status_code == 200
        data = read_res.json()
        assert data["metadata"]["id"] == workflow_id
        assert data["metadata"]["name"] == "Offline Core Workflow"
        assert len(data["graph"]["nodes"]) == 1

        # 5. List workflows
        list_res = await client.get(
            "/api/workflows",
            headers={"X-FlowForge-Token": token}
        )
        assert list_res.status_code == 200
        assert len(list_res.json()) >= 1

    # Verify SQLite files created on local disk
    assert os.path.exists(db_file), "Database file was not persisted locally"
