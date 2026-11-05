"""API tests for plugin listing and script validation endpoints."""

import pytest
import httpx
from engine.main import create_app
from engine.config import get_settings


@pytest.fixture(autouse=True)
def setup_auth(monkeypatch):
  settings = get_settings()
  monkeypatch.setattr(settings, "auth_token", "plugins_api_token_1234567890")


@pytest.mark.asyncio
async def test_list_plugins_endpoint():
  """Verifies GET /api/plugins returns registered plugin manifests."""
  app = create_app()
  headers = {"X-FlowForge-Token": "plugins_api_token_1234567890"}

  async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
    res = await client.get("/api/plugins", headers=headers)
    assert res.status_code == 200
    plugins = res.json()
    assert len(plugins) >= 2
    types = [p["node_type"] for p in plugins]
    assert "python_script" in types
    assert "javascript_script" in types


@pytest.mark.asyncio
async def test_validate_script_endpoint_success():
  """Verifies POST /api/runners/validate checks valid code successfully."""
  app = create_app()
  headers = {"X-FlowForge-Token": "plugins_api_token_1234567890"}

  async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
    # Python valid
    res_py = await client.post(
        "/api/runners/validate",
        json={"language": "python", "code": "def main(inputs):\n    return {'a': 1}", "entrypoint": "main"},
        headers=headers,
    )
    assert res_py.status_code == 200
    assert res_py.json()["valid"] is True
    assert len(res_py.json()["errors"]) == 0

    # JavaScript valid
    res_js = await client.post(
        "/api/runners/validate",
        json={"language": "javascript", "code": "function main(inputs) { return { a: 1 }; }", "entrypoint": "main"},
        headers=headers,
    )
    assert res_js.status_code == 200
    assert res_js.json()["valid"] is True
    assert len(res_js.json()["errors"]) == 0


@pytest.mark.asyncio
async def test_validate_script_endpoint_rejections():
  """Verifies POST /api/runners/validate flags syntax and security errors."""
  app = create_app()
  headers = {"X-FlowForge-Token": "plugins_api_token_1234567890"}

  async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
    # Python security violation
    res = await client.post(
        "/api/runners/validate",
        json={"language": "python", "code": "import os\ndef main(inputs):\n    return {}", "entrypoint": "main"},
        headers=headers,
    )
    assert res.status_code == 200
    data = res.json()
    assert data["valid"] is False
    assert any("forbidden module 'os'" in e for e in data["errors"])

    # JS security violation
    res_js = await client.post(
        "/api/runners/validate",
        json={"language": "javascript", "code": "function main(inputs) { process.exit(); }", "entrypoint": "main"},
        headers=headers,
    )
    assert res_js.status_code == 200
    data_js = res_js.json()
    assert data_js["valid"] is False
    assert any("process" in e for e in data_js["errors"])
