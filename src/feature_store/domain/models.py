"""Domain models for the Feature Store."""

from __future__ import annotations

import builtins
import uuid
from dataclasses import dataclass


@dataclass
class FeatureView:
    """Represents a feature view / feature group definition."""

    name: str
    entity_keys: tuple[str, ...]
    timestamp_column: str
    id: str | None = None
    created_timestamp_column: str | None = None
    features: dict[str, str] | None = None
    source: str | None = None
    tags: dict[str, str] | None = None
    owner: str | None = None

    def __post_init__(self):
        if self.id is None:
            self.id = str(uuid.uuid4())
        if self.features is None:
            self.features = {}
        if self.tags is None:
            self.tags = {}


@dataclass
class Feature:
    name: str
    dtype: str


@dataclass
class MaterializationRun:
    id: str
    feature_view_id: str
    status: str
    rows_written: int
    started_at: float
    completed_at: float | None = None
    error_message: str | None = None


@dataclass
class TrainingRow:
    entity_keys: dict[str, object]
    features: dict[str, object]
    label: object | None = None
    event_time: float | None = None


@dataclass
class IngestedData:
    feature_view_id: str
    rows: list[dict]
    event_timestamp: str


class FeatureViewRegistry:
    def __init__(self):
        self._views: dict[str, FeatureView] = {}

    def register(self, view: FeatureView) -> FeatureView:
        self._views[view.name] = view
        return view

    def get(self, name: str) -> FeatureView | None:
        return self._views.get(name)

    def list(self) -> builtins.list[FeatureView]:
        return list(self._views.values())

    def contains(self, name: str) -> bool:
        return name in self._views

    def get_by_entity_keys(self, entity_keys: tuple[str, ...]) -> builtins.list[FeatureView]:
        return [v for v in self._views.values() if v.entity_keys == entity_keys]

    def unregister(self, name: str) -> bool:
        if name in self._views:
            del self._views[name]
            return True
        return False
