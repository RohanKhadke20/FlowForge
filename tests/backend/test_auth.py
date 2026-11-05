"""Tests for Session Token Authentication."""

import pytest
from httpx import AsyncClient, ASGITransport
from engine.main import create_app
from engine.config import get_settings
from engine.persistence.db import init_db

@pytest.mark.asyncio
async def test_auth_rejection_missing_token(tmp_path):
    db_file = str(tmp_path / "test_auth.db")
    await init_db(db_file)
    settings = get_settings()
    settings.auth_token = "secret-token-12345"

    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Request without header
        response = await client.get("/api/workflows")
        assert response.status_code == 401
        assert "Unauthorized" in response.json()["detail"]

        # Request with invalid header
        response = await client.get(
            "/api/workflows",
            headers={"X-FlowForge-Token": "wrong-token"}
        )
        assert response.status_code == 401

        # Request with valid header
        response = await client.get(
            "/api/workflows",
            headers={"X-FlowForge-Token": "secret-token-12345"}
        )
        assert response.status_code == 200
