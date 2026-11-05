"""Integration tests for controlled script nodes (Python & JS) in workflow DAG execution."""

import pytest
import httpx
from engine.main import create_app
from engine.persistence.db import init_db
from engine.config import get_settings


@pytest.fixture(autouse=True)
async def setup_test_db(tmp_path, monkeypatch):
  test_db_path = tmp_path / "script_nodes_test.db"
  settings = get_settings()
  monkeypatch.setattr(settings, "db_path", str(test_db_path))
  monkeypatch.setattr(settings, "auth_token", "script_nodes_test_token_1234567890")
  await init_db()
  yield


@pytest.mark.asyncio
async def test_workflow_with_python_script_node():
  """Verifies executing a workflow containing a Python script node."""
  app = create_app()
  headers = {"X-FlowForge-Token": "script_nodes_test_token_1234567890"}

  async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
    # 1. Create workflow
    res = await client.post("/api/workflows", json={"name": "Python Script Workflow"}, headers=headers)
    wf_id = res.json()["metadata"]["id"]

    py_code = """
def main(inputs):
    data = inputs.get("input", {})
    val = data.get("val", 0)
    print(f"Multiplying {val} by 3")
    return {"result": val * 3}
"""

    graph = {
        "schema_version": "1.0.0",
        "nodes": [
            {
                "id": "s",
                "type": "start",
                "label": "Start",
                "position": {"x": 0.0, "y": 0.0},
                "inputs": [],
                "outputs": [{"name": "output", "port_type": "any", "required": True}],
                "config": {"default_payload": {"val": 14}},
            },
            {
                "id": "py",
                "type": "python_script",
                "label": "Triple Python",
                "position": {"x": 200.0, "y": 0.0},
                "inputs": [{"name": "input", "port_type": "any", "required": True}],
                "outputs": [{"name": "output", "port_type": "any", "required": True}],
                "config": {"code": py_code, "entrypoint": "main", "timeout_seconds": 5.0},
            },
            {
                "id": "e",
                "type": "end",
                "label": "End",
                "position": {"x": 400.0, "y": 0.0},
                "inputs": [{"name": "input", "port_type": "any", "required": True}],
                "outputs": [{"name": "result", "port_type": "any", "required": True}],
                "config": {},
            },
        ],
        "edges": [
            {"id": "e1", "source": "s", "source_handle": "output", "target": "py", "target_handle": "input"},
            {"id": "e2", "source": "py", "source_handle": "output", "target": "e", "target_handle": "input"},
        ],
    }

    # Save graph
    put_res = await client.put(f"/api/workflows/{wf_id}", json={"graph": graph}, headers=headers)
    assert put_res.status_code == 200

    # Start run
    run_res = await client.post(f"/api/workflows/{wf_id}/runs", json={}, headers=headers)
    assert run_res.status_code == 201
    run_id = run_res.json()["run_id"]

    # Poll until completed
    import asyncio
    for _ in range(40):
      poll = await client.get(f"/api/runs/{run_id}", headers=headers)
      if poll.json()["status"] in ("COMPLETED", "FAILED"):
        break
      await asyncio.sleep(0.1)

    assert poll.json()["status"] == "COMPLETED"
    outputs = poll.json()["outputs"]
    assert outputs["result"] == 42


@pytest.mark.asyncio
async def test_workflow_with_javascript_script_node():
  """Verifies executing a workflow containing a JavaScript script node."""
  app = create_app()
  headers = {"X-FlowForge-Token": "script_nodes_test_token_1234567890"}

  async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
    res = await client.post("/api/workflows", json={"name": "JS Script Workflow"}, headers=headers)
    wf_id = res.json()["metadata"]["id"]

    js_code = """
function main(inputs) {
    const raw = inputs.input || {};
    const text = raw.greeting || 'hello';
    return {
        result: text.toUpperCase() + '!!!',
        timestamp: Date.now()
    };
}
"""

    graph = {
        "schema_version": "1.0.0",
        "nodes": [
            {
                "id": "s",
                "type": "start",
                "label": "Start",
                "position": {"x": 0.0, "y": 0.0},
                "inputs": [],
                "outputs": [{"name": "output", "port_type": "any", "required": True}],
                "config": {"default_payload": {"greeting": "flowforge"}},
            },
            {
                "id": "js",
                "type": "javascript_script",
                "label": "Uppercase JS",
                "position": {"x": 200.0, "y": 0.0},
                "inputs": [{"name": "input", "port_type": "any", "required": True}],
                "outputs": [{"name": "output", "port_type": "any", "required": True}],
                "config": {"code": js_code, "entrypoint": "main", "timeout_seconds": 5.0},
            },
            {
                "id": "e",
                "type": "end",
                "label": "End",
                "position": {"x": 400.0, "y": 0.0},
                "inputs": [{"name": "input", "port_type": "any", "required": True}],
                "outputs": [{"name": "result", "port_type": "any", "required": True}],
                "config": {},
            },
        ],
        "edges": [
            {"id": "e1", "source": "s", "source_handle": "output", "target": "js", "target_handle": "input"},
            {"id": "e2", "source": "js", "source_handle": "output", "target": "e", "target_handle": "input"},
        ],
    }

    await client.put(f"/api/workflows/{wf_id}", json={"graph": graph}, headers=headers)
    run_res = await client.post(f"/api/workflows/{wf_id}/runs", json={}, headers=headers)
    run_id = run_res.json()["run_id"]

    import asyncio
    for _ in range(40):
      poll = await client.get(f"/api/runs/{run_id}", headers=headers)
      if poll.json()["status"] in ("COMPLETED", "FAILED"):
        break
      await asyncio.sleep(0.1)

    assert poll.json()["status"] == "COMPLETED"
    res_data = poll.json()["outputs"]["result"]
    assert res_data == "FLOWFORGE!!!"


@pytest.mark.asyncio
async def test_workflow_rejects_forbidden_python_import_at_validation():
  """Verifies that attempting to validate or run a workflow with forbidden code is rejected."""
  app = create_app()
  headers = {"X-FlowForge-Token": "script_nodes_test_token_1234567890"}

  async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
    res = await client.post("/api/workflows", json={"name": "Malicious WF"}, headers=headers)
    wf_id = res.json()["metadata"]["id"]

    bad_code = "import os\ndef main(inputs):\n    return {'bad': os.getcwd()}"
    graph = {
        "schema_version": "1.0.0",
        "nodes": [
            {
                "id": "s",
                "type": "start",
                "label": "Start",
                "position": {"x": 0.0, "y": 0.0},
                "inputs": [],
                "outputs": [{"name": "output", "port_type": "any", "required": True}],
                "config": {},
            },
            {
                "id": "py",
                "type": "python_script",
                "label": "Bad Python",
                "position": {"x": 200.0, "y": 0.0},
                "inputs": [{"name": "input", "port_type": "any", "required": True}],
                "outputs": [{"name": "output", "port_type": "any", "required": True}],
                "config": {"code": bad_code, "entrypoint": "main"},
            },
            {
                "id": "e",
                "type": "end",
                "label": "End",
                "position": {"x": 400.0, "y": 0.0},
                "inputs": [{"name": "input", "port_type": "any", "required": True}],
                "outputs": [{"name": "result", "port_type": "any", "required": True}],
                "config": {},
            },
        ],
        "edges": [
            {"id": "e1", "source": "s", "source_handle": "output", "target": "py", "target_handle": "input"},
            {"id": "e2", "source": "py", "source_handle": "output", "target": "e", "target_handle": "input"},
        ],
    }

    # Validate graph via API
    val_res = await client.post(f"/api/workflows/{wf_id}/validate", json={"graph": graph}, headers=headers)
    assert val_res.status_code == 200
    val_data = val_res.json()
    assert val_data["is_valid"] is False
    assert any("forbidden module 'os'" in err["message"] for err in val_data["errors"])


@pytest.mark.asyncio
async def test_chained_polyglot_python_and_javascript_workflow():
  """Verifies a polyglot DAG where Python output flows directly into JavaScript."""
  app = create_app()
  headers = {"X-FlowForge-Token": "script_nodes_test_token_1234567890"}

  async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
    res = await client.post("/api/workflows", json={"name": "Polyglot Workflow"}, headers=headers)
    wf_id = res.json()["metadata"]["id"]

    py_code = """
def main(inputs):
    x = inputs.get("input", {}).get("val", 5)
    return {"result": x + 10}
"""

    js_code = """
function main(inputs) {
    const pyVal = inputs.input; // integer 15
    return {
        squared: pyVal * pyVal
    };
}
"""

    graph = {
        "schema_version": "1.0.0",
        "nodes": [
            {
                "id": "s",
                "type": "start",
                "label": "Start",
                "position": {"x": 0.0, "y": 0.0},
                "inputs": [],
                "outputs": [{"name": "output", "port_type": "any", "required": True}],
                "config": {"default_payload": {"val": 5}},
            },
            {
                "id": "py",
                "type": "python_script",
                "label": "Add 10 (Py)",
                "position": {"x": 150.0, "y": 0.0},
                "inputs": [{"name": "input", "port_type": "any", "required": True}],
                "outputs": [{"name": "output", "port_type": "any", "required": True}],
                "config": {"code": py_code, "entrypoint": "main"},
            },
            {
                "id": "js",
                "type": "javascript_script",
                "label": "Square (JS)",
                "position": {"x": 300.0, "y": 0.0},
                "inputs": [{"name": "input", "port_type": "any", "required": True}],
                "outputs": [{"name": "output", "port_type": "any", "required": True}],
                "config": {"code": js_code, "entrypoint": "main"},
            },
            {
                "id": "e",
                "type": "end",
                "label": "End",
                "position": {"x": 450.0, "y": 0.0},
                "inputs": [{"name": "input", "port_type": "any", "required": True}],
                "outputs": [{"name": "result", "port_type": "any", "required": True}],
                "config": {},
            },
        ],
        "edges": [
            {"id": "e1", "source": "s", "source_handle": "output", "target": "py", "target_handle": "input"},
            {"id": "e2", "source": "py", "source_handle": "output", "target": "js", "target_handle": "input"},
            {"id": "e3", "source": "js", "source_handle": "output", "target": "e", "target_handle": "input"},
        ],
    }

    await client.put(f"/api/workflows/{wf_id}", json={"graph": graph}, headers=headers)
    run_res = await client.post(f"/api/workflows/{wf_id}/runs", json={}, headers=headers)
    run_id = run_res.json()["run_id"]

    import asyncio
    for _ in range(40):
      poll = await client.get(f"/api/runs/{run_id}", headers=headers)
      if poll.json()["status"] in ("COMPLETED", "FAILED"):
        break
      await asyncio.sleep(0.1)

    assert poll.json()["status"] == "COMPLETED"
    outputs = poll.json()["outputs"]["result"]
    # (5 + 10)^2 = 225
    assert outputs["squared"] == 225

