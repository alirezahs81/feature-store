"""Point-in-time correctness: future feature values must not leak."""

from feature_store.offline.store import OfflineStore


def test_pit_does_not_leak_future_values():
    store = OfflineStore(":memory:")
    store.write(
        "user_stats",
        [
            {"user_id": 1, "event_time": 100.0, "spend": 10.0},
            {"user_id": 1, "event_time": 200.0, "spend": 99.0},
        ],
        entity_keys=("user_id",),
        timestamp_column="event_time",
        feature_columns=["spend"],
    )
    pit = store.get_point_in_time("user_stats", {"user_id": 1}, as_of=150.0)
    assert pit is not None
    assert pit["spend"] == 10.0
    assert pit["__event_time"] == 100.0
    pit2 = store.get_point_in_time("user_stats", {"user_id": 1}, as_of=250.0)
    assert pit2["spend"] == 99.0
    store.close()


def test_pit_missing_entity_returns_none():
    store = OfflineStore(":memory:")
    assert store.get_point_in_time("user_stats", {"user_id": 9}, as_of=100.0) is None
    store.close()
