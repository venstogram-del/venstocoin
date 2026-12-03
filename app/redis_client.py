import json
import time
from typing import Any, Optional

from redis.asyncio import Redis

from app.config import get_settings


class CacheStore:
    """Unified Redis cache with transparent in-memory fallback for local dev."""

    def __init__(self, redis_url: str = "") -> None:
        self._redis: Optional[Redis] = None
        self._mem_kv: dict[str, tuple[str, float | None]] = {}
        if redis_url:
            self._redis = Redis.from_url(redis_url, decode_responses=True)

    @property
    def is_redis(self) -> bool:
        return self._redis is not None

    async def get(self, key: str) -> Optional[str]:
        if self._redis is not None:
            return await self._redis.get(key)
        entry = self._mem_kv.get(key)
        if entry is None:
            return None
        val, expires_at = entry
        if expires_at is not None and time.monotonic() > expires_at:
            self._mem_kv.pop(key, None)
            return None
        return val

    async def set(self, key: str, value: str, ex: int | None = None) -> None:
        if self._redis is not None:
            await self._redis.set(key, value, ex=ex)
            return
        expires_at = (time.monotonic() + ex) if ex else None
        self._mem_kv[key] = (value, expires_at)

    async def delete(self, key: str) -> None:
        if self._redis is not None:
            await self._redis.delete(key)
            return
        self._mem_kv.pop(key, None)

    async def incr_with_ttl(self, key: str, amount: int, ttl_seconds: int) -> int:
        if self._redis is not None:
            pipe = self._redis.pipeline()
            pipe.incrby(key, amount)
            pipe.expire(key, ttl_seconds, nx=True)
            res = await pipe.execute()
            return int(res[0])
        now = time.monotonic()
        entry = self._mem_kv.get(key)
        if entry is None or (entry[1] is not None and now > entry[1]):
            new_val = amount
            self._mem_kv[key] = (str(new_val), now + ttl_seconds)
            return new_val
        new_val = int(entry[0]) + amount
        self._mem_kv[key] = (str(new_val), entry[1])
        return new_val

    async def get_json(self, key: str) -> Any | None:
        raw = await self.get(key)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None

    async def set_json(self, key: str, data: Any, ex: int = 30) -> None:
        await self.set(key, json.dumps(data, ensure_ascii=False), ex=ex)

    async def close(self) -> None:
        if self._redis is not None:
            await self._redis.aclose()


_cache_store: CacheStore | None = None


def get_cache() -> CacheStore:
    global _cache_store
    if _cache_store is None:
        settings = get_settings()
        _cache_store = CacheStore(settings.REDIS_URL.strip())
    return _cache_store


async def reset_cache() -> None:
    global _cache_store
    if _cache_store is not None:
        await _cache_store.close()
    _cache_store = None
