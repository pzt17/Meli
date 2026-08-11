from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.store import NotFound, Store

SAMPLE = {
    "id": "MLA_TEST_1",
    "title": "Test Phone 128 GB",
    "description": "test",
    "price": 1000,
    "currency": "ARS",
    "condition": "new",
    "available_quantity": 10,
    "sold_quantity": 5,
    "rating": {"average": 4.5, "count": 100},
    "reviews_summary": "ok",
    "images": ["https://example.com/a.jpg"],
    "payment_methods": [
        {"id": "visa", "name": "Visa", "installments": 12, "interest_free": True}
    ],
    "seller": {
        "id": "S1",
        "nickname": "TEST_SELLER",
        "reputation_level": "5_green",
        "transactions": 10,
        "permalink": "https://example.com",
        "is_official_store": True,
        "location": "CABA",
    },
    "attributes": [{"id": "BRAND", "name": "Marca", "value": "X"}],
    "shipping": {
        "free_shipping": True,
        "mode": "me2",
        "estimated_delivery": "mañana",
    },
    "category": "Celulares",
}


@pytest.fixture
def client(tmp_path: Path):
    p = tmp_path / "items.json"
    p.write_text(json.dumps([SAMPLE]), encoding="utf-8")
    return TestClient(create_app(data_path=p))


def test_list_and_get(client: TestClient):
    items = client.get("/api/items").json()
    assert items[0]["id"] == "MLA_TEST_1"
    assert items[0]["thumbnail"].endswith("a.jpg")

    item = client.get("/api/items/MLA_TEST_1").json()
    assert item["seller"]["nickname"] == "TEST_SELLER"
    assert client.get("/api/items/NOPE").status_code == 404


def test_index(client: TestClient):
    r = client.get("/")
    assert r.status_code == 200
    assert b"mercado libre" in r.content.lower()


def test_store(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        Store(tmp_path / "nope.json")

    bad = tmp_path / "bad.json"
    bad.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError):
        Store(bad)

    p = tmp_path / "ok.json"
    p.write_text("[]", encoding="utf-8")
    s = Store(p)
    assert s.list() == []
    with pytest.raises(NotFound):
        s.get("x")

    row = dict(SAMPLE)
    row["id"] = "EMPTY"
    row["images"] = []
    p.write_text(json.dumps([row]), encoding="utf-8")
    s.reload()
    assert s.list()[0].thumbnail is None
