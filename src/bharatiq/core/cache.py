from typing import TypeVar

from pydantic import BaseModel
from redis.asyncio import Redis

from bharatiq.core.config import get_settings

T = TypeVar("T", bound=BaseModel)


class RedisCache:
    """Async Redis cache with TTL expiration and Pydantic v2 JSON serialization."""

    def __init__(self, ttl_seconds: int = 300, prefix: str = "bharatiq:analytics:") -> None:
        self.ttl_seconds = ttl_seconds
        self.prefix = prefix

    def _client(self) -> Redis:
        settings = get_settings()
        return Redis.from_url(settings.redis_url, decode_responses=True)

    def _full_key(self, key: str) -> str:
        return f"{self.prefix}{key}"

    async def get(self, key: str, model_type: type[T]) -> T | None:
        async with self._client() as client:
            raw = await client.get(self._full_key(key))
            if raw is None:
                return None
            return model_type.model_validate_json(raw)

    async def set(self, key: str, value: BaseModel) -> None:
        async with self._client() as client:
            await client.set(
                self._full_key(key),
                value.model_dump_json(),
                ex=self.ttl_seconds,
            )

    async def clear(self) -> int:
        async with self._client() as client:
            keys = [k async for k in client.scan_iter(match=f"{self.prefix}*")]
            if not keys:
                return 0
            return int(await client.delete(*keys))

    async def count(self) -> int:
        async with self._client() as client:
            return len([k async for k in client.scan_iter(match=f"{self.prefix}*")])


# Shared Redis cache for cross-company analytics (5-minute TTL)
analytics_cache = RedisCache(ttl_seconds=300)
