"""Training dataset builder must only join features with event_time <= label time."""

from feature_store.domain.models import FeatureView
from feature_store.offline.store import OfflineStore
from feature_store.training.dataset import build_training_rows


def test_training_rows_no_leakage():
    offline = OfflineStore(":memory:")
    offline.write(
        "user_stats",
        [
            {"user_id": 1, "event_time": 10.0, "f": 1},
            {"user_id": 1, "event_time": 30.0, "f": 3},
        ],
        entity_keys=("user_id",),
        timestamp_column="event_time",
        feature_columns=["f"],
    )
    view = FeatureView(name="user_stats", entity_keys=("user_id",), timestamp_column="event_time")
    rows = build_training_rows(
        offline,
        [view],
        [{"user_id": 1, "event_time": 20.0, "label": 1}],
        entity_key_columns=("user_id",),
        timestamp_column="event_time",
        label_column="label",
    )
    assert len(rows) == 1
    assert rows[0].features["user_stats__f"] == 1
    assert rows[0].label == 1
    offline.close()
