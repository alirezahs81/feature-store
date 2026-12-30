# Feature Store

**Local-first Feature Store** for ML training and low-latency serving — with **point-in-time correct joins** to prevent leakage.

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Inspired by Feast concepts, intentionally smaller and fully runnable offline (SQLite + in-memory online store).

## Why point-in-time correctness matters

For a label at time **T**, only feature values with `event_time <= T` must be used.
If the store leaks future values, offline metrics look great and production collapses.

This project treats PIT joins as a first-class requirement and ships tests that fail if leakage appears.

## Features (MVP)

- Offline store (SQLite) with point-in-time retrieval
- Online store (in-memory)
- Materialization offline → online (latest values)
- Point-in-time training dataset builder
- Feature view registry (in-memory)
- FastAPI online get/put + Typer CLI
- PIT leakage unit tests

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
feature-store version
```

### Python API (sketch)

```python
from feature_store.offline import OfflineStore
from feature_store.online import InMemoryOnlineStore
from feature_store.domain.models import FeatureView
from feature_store.materialize import materialize
from feature_store.training import build_training_rows

offline = OfflineStore("features.db")
offline.write(
    "user_stats",
    [{"user_id": 1, "event_time": 100.0, "spend": 10.0}],
    entity_keys=("user_id",),
    timestamp_column="event_time",
)

view = FeatureView(name="user_stats", entity_keys=("user_id",), timestamp_column="event_time")
online = InMemoryOnlineStore()
materialize(view, offline, online)

rows = build_training_rows(
    offline,
    [view],
    [{"user_id": 1, "event_time": 150.0, "label": 1}],
    entity_key_columns=("user_id",),
    timestamp_column="event_time",
    label_column="label",
)
```

## License

MIT — Copyright (c) 2026 Alireza Hasheminasab
