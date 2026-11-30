import asyncio

import httpx
import pytest
from pydantic import BaseModel

from bharatiq.core.cache import RedisCache, analytics_cache


class _SamplePayload(BaseModel):
    name: str
    value: int


@pytest.mark.asyncio
async def test_redis_cache_hit_miss_and_expiry() -> None:
    cache = RedisCache(ttl_seconds=1, prefix="bharatiq:test:")
    await cache.clear()

    assert await cache.get("missing", _SamplePayload) is None

    await cache.set("k1", _SamplePayload(name="TCS", value=42))
    cached = await cache.get("k1", _SamplePayload)
    assert cached == _SamplePayload(name="TCS", value=42)
    assert await cache.count() == 1

    # Wait for 1-second TTL to expire in Redis
    await asyncio.sleep(1.1)
    assert await cache.get("k1", _SamplePayload) is None
    assert await cache.count() == 0


@pytest.mark.asyncio
async def test_redis_cache_clear() -> None:
    cache = RedisCache(ttl_seconds=60, prefix="bharatiq:test_clear:")
    await cache.set("a", _SamplePayload(name="A", value=1))
    await cache.set("b", _SamplePayload(name="B", value=2))

    deleted = await cache.clear()
    assert deleted == 2
    assert await cache.count() == 0


@pytest.mark.asyncio
async def test_analytics_populates_redis_cache(client: httpx.AsyncClient) -> None:
    await analytics_cache.clear()
    assert await analytics_cache.count() == 0

    res = await client.get("/api/v1/analytics/compare", params={"tickers": "TCS,INFY"})
    assert res.status_code == 200
    assert await analytics_cache.count() == 1

    # Repeat call serves from Redis and returns identical JSON
    res2 = await client.get("/api/v1/analytics/compare", params={"tickers": "TCS,INFY"})
    assert res2.status_code == 200
    assert res2.json() == res.json()
