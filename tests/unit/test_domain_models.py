"""Unit tests for domain models and in-memory feature view registry."""

from __future__ import annotations

import pytest

from feature_store.domain.models import Feature, FeatureView, FeatureViewRegistry, TrainingRow


class TestFeatureView:
    def test_auto_id_and_defaults(self):
        view = FeatureView(
            name="user_stats",
            entity_keys=("user_id",),
            timestamp_column="event_time",
        )
        assert view.id is not None
        assert len(view.id) == 36  # uuid4 string
        assert view.features == {}
        assert view.tags == {}

    def test_explicit_features(self):
        view = FeatureView(
            name="orders",
            entity_keys=("order_id", "user_id"),
            timestamp_column="ts",
            features={"amount": "float", "status": "str"},
            tags={"team": "growth"},
        )
        assert view.features["amount"] == "float"
        assert view.tags["team"] == "growth"
        assert view.entity_keys == ("order_id", "user_id")


class TestFeatureViewRegistry:
    def test_register_get_list(self):
        reg = FeatureViewRegistry()
        view = FeatureView(
            name="user_stats",
            entity_keys=("user_id",),
            timestamp_column="event_time",
        )
        reg.register(view)

        assert reg.contains("user_stats")
        assert reg.get("user_stats") is view
        assert reg.get("missing") is None
        assert len(reg.list()) == 1

    def test_unregister(self):
        reg = FeatureViewRegistry()
        reg.register(
            FeatureView(
                name="a",
                entity_keys=("id",),
                timestamp_column="t",
            )
        )
        assert reg.unregister("a") is True
        assert reg.unregister("a") is False
        assert not reg.contains("a")

    def test_get_by_entity_keys(self):
        reg = FeatureViewRegistry()
        v1 = FeatureView(name="u1", entity_keys=("user_id",), timestamp_column="t")
        v2 = FeatureView(name="u2", entity_keys=("user_id",), timestamp_column="t")
        v3 = FeatureView(name="o1", entity_keys=("order_id",), timestamp_column="t")
        for v in (v1, v2, v3):
            reg.register(v)

        matches = reg.get_by_entity_keys(("user_id",))
        names = {m.name for m in matches}
        assert names == {"u1", "u2"}

    def test_register_overwrites_same_name(self):
        reg = FeatureViewRegistry()
        first = FeatureView(name="x", entity_keys=("a",), timestamp_column="t")
        second = FeatureView(name="x", entity_keys=("b",), timestamp_column="t")
        reg.register(first)
        reg.register(second)
        assert reg.get("x") is second
        assert len(reg.list()) == 1


class TestFeatureAndTrainingRow:
    def test_feature_dataclass(self):
        f = Feature(name="age", dtype="int")
        assert f.name == "age"
        assert f.dtype == "int"

    def test_training_row(self):
        row = TrainingRow(
            entity_keys={"user_id": 1},
            features={"age": 30},
            label=1,
            event_time=1.0,
        )
        assert row.label == 1
        assert row.features["age"] == 30
