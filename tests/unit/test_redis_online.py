"""Redis online store tests (in-process fake client — no real Redis required)."""

from __future__ import annotations

from feature_store.domain.models import FeatureView
from feature_store.materialize.job import materialize
from feature_store.offline.store import OfflineStore
from feature_store.online.store import RedisOnlineStore, create_online_store


class _FakeRedis:
    """Minimal Redis subset used by RedisOnlineStore."""

    def __init__(self) -> None:
        self._kv: dict[str, str] = {}

    def set(self, key: str, value: str) -> bool:
        self._kv[key] = value
        return True

    def get(self, key: str) -> str | None:
        return self._kv.get(key)

    def delete(self, key: str) -> int:
        if key in self._kv:
            del self._kv[key]
            return 1
        return 0


def test_redis_online_put_get_delete():
    store = RedisOnlineStore(client=_FakeRedis(), prefix="test")
    store.put("user_stats", {"user_id": 1}, {"spend": 42.0})
    assert store.get("user_stats", {"user_id": 1}) == {"spend": 42.0}
    assert store.delete("user_stats", {"user_id": 1}) is True
    assert store.get("user_stats", {"user_id": 1}) is None


def test_create_online_store_memory():
    s = create_online_store("memory")
    s.put("v", {"id": 1}, {"a": 1})
    assert s.get("v", {"id": 1})["a"] == 1


def test_materialize_into_redis():
    offline = OfflineStore(":memory:")
    offline.write(
        "user_stats",
        [{"user_id": 1, "event_time": 1.0, "x": 7}],
        entity_keys=("user_id",),
        timestamp_column="event_time",
        feature_columns=["x"],
    )
    view = FeatureView(name="user_stats", entity_keys=("user_id",), timestamp_column="event_time")
    online = RedisOnlineStore(client=_FakeRedis())
    run = materialize(view, offline, online)
    assert run.status == "succeeded"
    assert online.get("user_stats", {"user_id": 1})["x"] == 7
    offline.close()


def test_redis_key_isolation():
    client = _FakeRedis()
    a = RedisOnlineStore(client=client, prefix="a")
    b = RedisOnlineStore(client=client, prefix="b")
    a.put("v", {"id": 1}, {"x": 1})
    assert b.get("v", {"id": 1}) is None
    assert a.get("v", {"id": 1}) == {"x": 1}
