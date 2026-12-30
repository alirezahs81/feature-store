"""Materialize latest offline features into the online store."""

from __future__ import annotations

import time
from typing import Any

from feature_store.domain.models import FeatureView, MaterializationRun
from feature_store.offline.store import OfflineStore


def materialize(
    view: FeatureView,
    offline: OfflineStore,
    online: Any,
    *,
    run_id: str | None = None,
) -> MaterializationRun:
    """Copy latest offline values into any online store (memory or Redis)."""
    started = time.time()
    rid = run_id or f"mat-{int(started)}"
    try:
        entities = offline.list_entities(view.name)
        rows = 0
        for entity in entities:
            latest = offline.get_latest(view.name, entity)
            if latest is None:
                continue
            values = {k: v for k, v in latest.items() if not k.startswith("__")}
            online.put(view.name, entity, values)
            rows += 1
        return MaterializationRun(
            id=rid,
            feature_view_id=view.id or view.name,
            status="succeeded",
            rows_written=rows,
            started_at=started,
            completed_at=time.time(),
        )
    except Exception as e:  # noqa: BLE001
        return MaterializationRun(
            id=rid,
            feature_view_id=view.id or view.name,
            status="failed",
            rows_written=0,
            started_at=started,
            completed_at=time.time(),
            error_message=str(e),
        )
