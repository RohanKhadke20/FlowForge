"""Tests for Health and Version Endpoints."""

import pytest
from httpx import AsyncClient, ASGITransport
from engine.main import create_app
from engine.config import get_settings

@pytest.mark.asyncio
async def test_health_endpoint():
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "flowforge-backend"
        assert data["version"] == "0.1.0"

@pytest.mark.asyncio
async def test_version_endpoint():
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/version")
        assert response.status_code == 200
        data = response.json()
        assert data["version"] == "0.1.0"
        assert data["schema_version"] == "1.0.0"
        assert "python_version" in data
