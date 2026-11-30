# Feature Store

**Local-first Feature Store** for ML training and low-latency serving — with **point-in-time correct joins** to prevent leakage.

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Inspired by Feast concepts, intentionally smaller and fully runnable offline (SQLite + in-memory online store; optional Redis).

## Why point-in-time correctness matters

For a label at time **T**, only feature values with `event_time <= T` must be used.
If the store leaks future values, offline metrics look great and production collapses.

This project treats PIT joins as a first-class requirement and ships tests that fail if leakage appears.

## Features

- Offline store (SQLite)
- Online store (memory / Redis)
- Materialization offline → online
- Point-in-time training dataset builder
- Feature view registry
- FastAPI + Typer CLI
- PIT leakage unit tests

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
feature-store --help
```

## License

MIT — Copyright (c) 2026 Alireza Hasheminasab
