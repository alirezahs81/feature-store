"""Point-in-time correct training dataset builder."""

from __future__ import annotations

from typing import Any

from feature_store.domain.models import FeatureView, TrainingRow
from feature_store.offline.store import OfflineStore


def build_training_rows(
    offline: OfflineStore,
    views: list[FeatureView],
    entity_rows: list[dict[str, Any]],
    *,
    entity_key_columns: tuple[str, ...],
    timestamp_column: str,
    label_column: str | None = None,
) -> list[TrainingRow]:
    """Join features as-of each entity row's event time (no future leakage)."""
    out: list[TrainingRow] = []
    for row in entity_rows:
        entity = {k: row[k] for k in entity_key_columns}
        ts = row[timestamp_column]
        if hasattr(ts, "timestamp"):
            ts_f = float(ts.timestamp())
        else:
            ts_f = float(ts)
        features: dict[str, Any] = {}
        for view in views:
            pit = offline.get_point_in_time(view.name, entity, ts_f)
            if pit is None:
                continue
            for k, v in pit.items():
                if k.startswith("__"):
                    continue
                features[f"{view.name}__{k}"] = v
        label = row.get(label_column) if label_column else None
        out.append(
            TrainingRow(
                entity_keys=entity,
                features=features,
                label=label,
                event_time=ts_f,
            )
        )
    return out
