"""Minimal FastAPI surface for online feature reads."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from feature_store.online.store import InMemoryOnlineStore

app = FastAPI(title="Feature Store", version="0.1.0")
_online = InMemoryOnlineStore()


class PutRequest(BaseModel):
    feature_view: str
    entity: dict[str, Any]
    values: dict[str, Any]


class GetRequest(BaseModel):
    feature_view: str
    entity: dict[str, Any]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/online/put")
def online_put(req: PutRequest) -> dict[str, str]:
    _online.put(req.feature_view, req.entity, req.values)
    return {"status": "ok"}


@app.post("/online/get")
def online_get(req: GetRequest) -> dict[str, Any]:
    values = _online.get(req.feature_view, req.entity)
    if values is None:
        raise HTTPException(status_code=404, detail="features not found")
    return {"feature_view": req.feature_view, "entity": req.entity, "values": values}
