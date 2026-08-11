from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.store import Item, ItemSummary, NotFound, Store

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "items.json"
STATIC = ROOT / "static"


def create_app(data_path: Path | None = None) -> FastAPI:
    app = FastAPI(title="Item API")
    app.state.store = Store(data_path or DATA)

    @app.get("/api/items", response_model=list[ItemSummary])
    def list_items(request: Request):
        return request.app.state.store.list()

    @app.get("/api/items/{item_id}", response_model=Item)
    def get_item(item_id: str, request: Request):
        try:
            return request.app.state.store.get(item_id)
        except NotFound as e:
            raise HTTPException(404, detail=str(e)) from e

    @app.get("/")
    def index():
        return FileResponse(STATIC / "index.html")

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app


app = create_app()
