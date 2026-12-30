from feature_store.domain.models import FeatureView
from feature_store.materialize.job import materialize
from feature_store.offline.store import OfflineStore
from feature_store.online.store import InMemoryOnlineStore


def test_materialize_latest_to_online():
    offline = OfflineStore(":memory:")
    offline.write(
        "user_stats",
        [
            {"user_id": 1, "event_time": 1.0, "x": 1},
            {"user_id": 1, "event_time": 2.0, "x": 2},
        ],
        entity_keys=("user_id",),
        timestamp_column="event_time",
        feature_columns=["x"],
    )
    view = FeatureView(name="user_stats", entity_keys=("user_id",), timestamp_column="event_time")
    online = InMemoryOnlineStore()
    run = materialize(view, offline, online)
    assert run.status == "succeeded"
    assert run.rows_written == 1
    assert online.get("user_stats", {"user_id": 1})["x"] == 2
    offline.close()
