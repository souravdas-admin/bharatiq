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
async def test_watchlist_crud_lifecycle(client: httpx.AsyncClient) -> None:
    email = f"wl_{uuid.uuid4().hex[:8]}@bharatiq.in"
    password = "StrongPassword123!"

    try:
        # 1. Register and login
        await client.post(
            "/api/v1/auth/register",
            json={"email": email, "full_name": "Watchlist User", "password": password},
        )
        login = await client.post(
            "/api/v1/auth/login",
            data={"username": email, "password": password},
        )
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        # 2. Add TCS and HDFC Bank
        add_tcs = await client.post(
            "/api/v1/watchlists",
            json={"identifier": "TCS", "notes": "High ROE IT leader"},
            headers=headers,
        )
        assert add_tcs.status_code == 201
        assert add_tcs.json()["display_name"] == "TCS"

        add_hdfc = await client.post(
            "/api/v1/watchlists",
            json={"identifier": "HDFCBANK"},
            headers=headers,
        )
        assert add_hdfc.status_code == 201

        # 3. Duplicate add returns 409
        dup = await client.post(
            "/api/v1/watchlists",
            json={"identifier": "TCS"},
            headers=headers,
        )
        assert dup.status_code == 409

        # 4. List watchlist returns both
        listed = await client.get("/api/v1/watchlists", headers=headers)
        assert listed.status_code == 200
        assert listed.json()["total"] == 2

        # 5. Remove TCS and verify 1 remains
        removed = await client.delete("/api/v1/watchlists/TCS", headers=headers)
        assert removed.status_code == 204

        listed_after = await client.get("/api/v1/watchlists", headers=headers)
        assert listed_after.json()["total"] == 1
        assert listed_after.json()["items"][0]["display_name"] == "HDFC Bank"
    finally:
        await _delete_user_by_email(email)


@pytest.mark.asyncio
async def test_watchlist_requires_authentication(client: httpx.AsyncClient) -> None:
    res = await client.get("/api/v1/watchlists")
    assert res.status_code == 401
