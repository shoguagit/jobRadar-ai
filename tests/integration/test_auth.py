import pytest


class TestRegister:
    async def test_register_success(self, client):
        response = await client.post("/api/v1/auth/register", json={
            "email": "nuevo@jobradar.ai",
            "password": "password123",
            "full_name": "Nuevo Usuario",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "nuevo@jobradar.ai"
        assert "hashed_password" not in data  # nunca exponer el hash
        assert data["is_active"] is True

    async def test_register_duplicate_email(self, client):
        payload = {"email": "dup@jobradar.ai", "password": "password123"}
        await client.post("/api/v1/auth/register", json=payload)
        response = await client.post("/api/v1/auth/register", json=payload)
        assert response.status_code == 400
        assert "ya está registrado" in response.json()["detail"]

    async def test_register_invalid_email(self, client):
        response = await client.post("/api/v1/auth/register", json={
            "email": "no-es-un-email",
            "password": "password123",
        })
        assert response.status_code == 422  # Pydantic validation error

    async def test_register_short_password(self, client):
        response = await client.post("/api/v1/auth/register", json={
            "email": "test2@jobradar.ai",
            "password": "corta",  # menos de 8 chars
        })
        assert response.status_code == 422


class TestLogin:
    async def test_login_success(self, client, registered_user):
        response = await client.post("/api/v1/auth/login", json={
            "email": "test@jobradar.ai",
            "password": "testPassword123",
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        assert data["user"]["email"] == "test@jobradar.ai"

    async def test_login_wrong_password(self, client, registered_user):
        response = await client.post("/api/v1/auth/login", json={
            "email": "test@jobradar.ai",
            "password": "passwordIncorrecto",
        })
        assert response.status_code == 401

    async def test_login_nonexistent_user(self, client):
        response = await client.post("/api/v1/auth/login", json={
            "email": "noexiste@jobradar.ai",
            "password": "password123",
        })
        assert response.status_code == 401


class TestProtectedEndpoints:
    async def test_jobs_requires_auth(self, client):
        response = await client.get("/api/v1/jobs/")
        assert response.status_code == 401

    async def test_jobs_with_valid_token(self, client, auth_headers):
        response = await client.get("/api/v1/jobs/", headers=auth_headers)
        assert response.status_code == 200
        assert isinstance(response.json(), list)