"""Typer CLI for feature-store."""

from __future__ import annotations

import json
from pathlib import Path

import typer

from feature_store.domain.models import FeatureView, FeatureViewRegistry
from feature_store.materialize.job import materialize
from feature_store.offline.store import OfflineStore
from feature_store.online.store import InMemoryOnlineStore

cli = typer.Typer(help="Local-first Feature Store CLI")
_registry = FeatureViewRegistry()


@cli.command("register-view")
def register_view(
    name: str = typer.Option(..., help="Feature view name"),
    entity_keys: str = typer.Option(..., help="Comma-separated entity key columns"),
    timestamp_column: str = typer.Option("event_time", help="Timestamp column name"),
) -> None:
    keys = tuple(k.strip() for k in entity_keys.split(",") if k.strip())
    view = FeatureView(name=name, entity_keys=keys, timestamp_column=timestamp_column)
    _registry.register(view)
    typer.echo(json.dumps({"registered": view.name, "id": view.id}))


@cli.command("write-offline")
def write_offline(
    view: str = typer.Option(..., help="Feature view name"),
    db: Path = typer.Option(Path("feature_store.db"), help="SQLite path"),
    entity_keys: str = typer.Option(..., help="Comma-separated entity keys"),
    timestamp_column: str = typer.Option("event_time"),
    rows_json: Path = typer.Option(..., help="JSON file: list of row dicts"),
) -> None:
    keys = tuple(k.strip() for k in entity_keys.split(",") if k.strip())
    data = json.loads(rows_json.read_text())
    store = OfflineStore(db)
    n = store.write(view, data, entity_keys=keys, timestamp_column=timestamp_column)
    store.close()
    typer.echo(json.dumps({"written": n, "db": str(db)}))


@cli.command("materialize")
def materialize_cmd(
    view: str = typer.Option(...),
    db: Path = typer.Option(Path("feature_store.db")),
    entity_keys: str = typer.Option("user_id"),
    timestamp_column: str = typer.Option("event_time"),
) -> None:
    keys = tuple(k.strip() for k in entity_keys.split(",") if k.strip())
    fv = FeatureView(name=view, entity_keys=keys, timestamp_column=timestamp_column)
    offline = OfflineStore(db)
    online = InMemoryOnlineStore()
    result = materialize(fv, offline, online)
    offline.close()
    typer.echo(
        json.dumps(
            {
                "status": result.status,
                "rows_written": result.rows_written,
                "error": result.error_message,
            }
        )
    )


@cli.command("version")
def version() -> None:
    typer.echo("feature-store 0.1.0")


if __name__ == "__main__":
    cli()
