"""Tests for Zero-Cloud Egress and Security Boundary Enforcement."""

import json
import os
import pytest
from engine.config import Settings, get_settings
from engine.main import create_app
from httpx import AsyncClient, ASGITransport

def test_host_binding_security_enforcement():
    # Attempting to bind non-loopback host must fail
    with pytest.raises(ValueError, match="Security Violation"):
        from engine.config import parse_cli_args_and_init_settings
        import sys
        # Simulate CLI arguments with 0.0.0.0
        sys.argv = ["engine.main", "--host", "0.0.0.0"]
        parse_cli_args_and_init_settings()

@pytest.mark.asyncio
async def test_cors_disallows_external_origin():
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Request with disallowed cloud origin
        response = await client.options(
            "/health",
            headers={
                "Origin": "https://malicious-cloud-site.com",
                "Access-Control-Request-Method": "GET"
            }
        )
        # Should not echo back the malicious origin
        assert response.headers.get("access-control-allow-origin") != "https://malicious-cloud-site.com"

@pytest.mark.asyncio
async def test_malicious_host_header_rejected():
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Request with spoofed malicious Host header
        response = await client.get(
            "/health",
            headers={"Host": "malicious-domain.com"}
        )
        assert response.status_code == 400
        assert "Invalid host header" in response.text

def test_token_not_leaked_in_stdout_or_logs(capsys):
    secret_token = "super_secret_session_token_999888777"
    import sys
    from engine.config import parse_cli_args_and_init_settings
    sys.argv = ["engine.main", "--token", secret_token]
    settings = parse_cli_args_and_init_settings()
    assert settings.auth_token == secret_token

    # Verify standard output and standard error do not contain the secret token
    captured = capsys.readouterr()
    assert secret_token not in captured.out
    assert secret_token not in captured.err

def test_tauri_csp_configuration():
    tauri_conf_path = os.path.join("src-tauri", "tauri.conf.json")
    assert os.path.exists(tauri_conf_path), "tauri.conf.json must exist"
    with open(tauri_conf_path, "r", encoding="utf-8") as f:
        conf = json.load(f)

    csp = conf.get("app", {}).get("security", {}).get("csp", "")
    assert "default-src 'self'" in csp
    assert "connect-src 'self' http://127.0.0.1:* ws://127.0.0.1:*" in csp
    # Ensure no external hosts or wildcard https: are present
    assert "https://" not in csp
    assert "http://*" not in csp

def test_tauri_capability_permissions():
    cap_path = os.path.join("src-tauri", "capabilities", "default.json")
    assert os.path.exists(cap_path), "capabilities/default.json must exist"
    with open(cap_path, "r", encoding="utf-8") as f:
        cap = json.load(f)

    perms = cap.get("permissions", [])
    assert perms == ["core:default"], f"Permissions should be strictly minimal, got {perms}"
