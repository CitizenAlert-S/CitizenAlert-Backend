import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_register_user(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "name": "Jane Citizen",
            "email": "jane@citizen.org",
            "password": "securepassword123"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Jane Citizen"
    assert data["email"] == "jane@citizen.org"
    assert "id" in data
    assert data["role"] == "citizen"

@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient):
    # First signup
    await client.post(
        "/api/v1/auth/register",
        json={
            "name": "Duplicate User",
            "email": "duplicate@citizen.org",
            "password": "securepassword123"
        }
    )
    # Second signup with same email
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "name": "Duplicate User 2",
            "email": "duplicate@citizen.org",
            "password": "securepassword123"
        }
    )
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"]

@pytest.mark.asyncio
async def test_login_success(client: AsyncClient):
    # Register first
    await client.post(
        "/api/v1/auth/register",
        json={
            "name": "Login User",
            "email": "login@citizen.org",
            "password": "securepassword123"
        }
    )
    # Login
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "login@citizen.org",
            "password": "securepassword123"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"

@pytest.mark.asyncio
async def test_get_me(client: AsyncClient):
    # Register and login
    await client.post(
        "/api/v1/auth/register",
        json={
            "name": "Me User",
            "email": "me@citizen.org",
            "password": "securepassword123"
        }
    )
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "me@citizen.org",
            "password": "securepassword123"
        }
    )
    token = login_resp.json()["access_token"]
    
    # Get profile
    response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Me User"
    assert data["email"] == "me@citizen.org"
