import uuid

import httpx
import pytest
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from bharatiq.core.config import get_settings
from bharatiq.modules.auth.models import User


async def _delete_user_by_email(email: str) -> None:
    settings = get_settings()
    engine = create_async_engine(settings.database_url, poolclass=NullPool)
    session_maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    try:
        async with session_maker() as session:
            await session.execute(delete(User).where(User.email == email))
            await session.commit()
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_register_login_and_access_protected_me(client: httpx.AsyncClient) -> None:
    email = f"test_{uuid.uuid4().hex[:8]}@bharatiq.in"
    password = "StrongPassword123!"

    try:
        # 1. Register
        reg = await client.post(
            "/api/v1/auth/register",
            json={"email": email, "full_name": "Test Investor", "password": password},
        )
        assert reg.status_code == 201
        assert reg.json()["email"] == email

        # 2. Duplicate registration returns 409
        dup = await client.post(
            "/api/v1/auth/register",
            json={"email": email, "full_name": "Test Investor", "password": password},
        )
        assert dup.status_code == 409

        # 3. Login (OAuth2 form data)
        login = await client.post(
            "/api/v1/auth/login",
            data={"username": email, "password": password},
        )
        assert login.status_code == 200
        token = login.json()["access_token"]
        assert token

        # 4. Access protected /me with Bearer token
        me = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert me.status_code == 200
        assert me.json()["email"] == email
        assert me.json()["full_name"] == "Test Investor"
    finally:
        await _delete_user_by_email(email)


@pytest.mark.asyncio
async def test_protected_me_rejects_missing_or_invalid_token(client: httpx.AsyncClient) -> None:
    no_token = await client.get("/api/v1/auth/me")
    assert no_token.status_code == 401

    bad_token = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not.a.real.token"},
    )
    assert bad_token.status_code == 401
