"""Online feature stores for low-latency serving."""

from __future__ import annotations

import json
from typing import Any, Protocol


def _entity_key(keys: dict[str, Any]) -> str:
    return json.dumps(keys, sort_keys=True, default=str)


def _redis_key(feature_view: str, entity: dict[str, Any], *, prefix: str = "fs") -> str:
    return f"{prefix}:{feature_view}:{_entity_key(entity)}"


class OnlineStore(Protocol):
    def put(self, feature_view: str, entity: dict[str, Any], values: dict[str, Any]) -> None: ...
    def get(self, feature_view: str, entity: dict[str, Any]) -> dict[str, Any] | None: ...
    def delete(self, feature_view: str, entity: dict[str, Any]) -> bool: ...


class InMemoryOnlineStore:
    """Process-local online store (default for local-first use)."""

    def __init__(self) -> None:
        self._data: dict[str, dict[str, dict[str, Any]]] = {}

    def put(self, feature_view: str, entity: dict[str, Any], values: dict[str, Any]) -> None:
        bucket = self._data.setdefault(feature_view, {})
        bucket[_entity_key(entity)] = dict(values)

    def get(self, feature_view: str, entity: dict[str, Any]) -> dict[str, Any] | None:
        bucket = self._data.get(feature_view) or {}
        val = bucket.get(_entity_key(entity))
        return dict(val) if val is not None else None

    def delete(self, feature_view: str, entity: dict[str, Any]) -> bool:
        bucket = self._data.get(feature_view) or {}
        key = _entity_key(entity)
        if key in bucket:
            del bucket[key]
            return True
        return False

    def clear(self) -> None:
        self._data.clear()


class RedisOnlineStore:
    """Redis-backed online store for multi-process / multi-host serving.

    Parameters
    ----------
    url:
        Redis URL, e.g. ``redis://localhost:6379/0``.
    prefix:
        Key namespace prefix.
    client:
        Optional pre-built redis client (useful for tests).
    """

    def __init__(
        self,
        url: str = "redis://localhost:6379/0",
        *,
        prefix: str = "fs",
        client: Any | None = None,
    ) -> None:
        self.prefix = prefix
        if client is not None:
            self._client = client
        else:
            import redis  # lazy import

            self._client = redis.Redis.from_url(url, decode_responses=True)

    def put(self, feature_view: str, entity: dict[str, Any], values: dict[str, Any]) -> None:
        key = _redis_key(feature_view, entity, prefix=self.prefix)
        self._client.set(key, json.dumps(values, default=str))

    def get(self, feature_view: str, entity: dict[str, Any]) -> dict[str, Any] | None:
        key = _redis_key(feature_view, entity, prefix=self.prefix)
        raw = self._client.get(key)
        if raw is None:
            return None
        data = json.loads(raw)
        return dict(data) if isinstance(data, dict) else None

    def delete(self, feature_view: str, entity: dict[str, Any]) -> bool:
        key = _redis_key(feature_view, entity, prefix=self.prefix)
        return bool(self._client.delete(key))


def create_online_store(
    backend: str = "memory",
    *,
    redis_url: str = "redis://localhost:6379/0",
    prefix: str = "fs",
) -> OnlineStore:
    """Factory: ``memory`` (default) or ``redis``."""
    backend = backend.lower().strip()
    if backend in {"memory", "mem", "inmemory", "in-memory"}:
        return InMemoryOnlineStore()
    if backend in {"redis"}:
        return RedisOnlineStore(url=redis_url, prefix=prefix)
    raise ValueError(f"Unknown online store backend: {backend!r}")
