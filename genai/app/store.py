from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


class Item(BaseModel):
    id: str
    title: str
    description: str
    price: float = Field(ge=0)
    currency: str
    condition: Literal["new", "used"]
    available_quantity: int = Field(ge=0)
    sold_quantity: int = Field(ge=0)
    rating: dict
    reviews_summary: str
    images: list[str]
    payment_methods: list[dict]
    seller: dict
    attributes: list[dict]
    shipping: dict
    category: str


class ItemSummary(BaseModel):
    id: str
    title: str
    price: float
    currency: str
    thumbnail: str | None = None
    condition: Literal["new", "used"]


class NotFound(Exception):
    def __init__(self, item_id: str):
        self.item_id = item_id
        super().__init__(f"Item '{item_id}' not found")


class Store:
    def __init__(self, path: Path):
        self.path = path
        self.items: dict[str, Item] = {}
        self.reload()

    def reload(self) -> None:
        if not self.path.exists():
            raise FileNotFoundError(f"missing {self.path}")
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(raw, list):
            raise ValueError("items.json must be a list")
        self.items = {i.id: i for i in (Item.model_validate(r) for r in raw)}

    def list(self) -> list[ItemSummary]:
        out = []
        for i in self.items.values():
            out.append(
                ItemSummary(
                    id=i.id,
                    title=i.title,
                    price=i.price,
                    currency=i.currency,
                    thumbnail=i.images[0] if i.images else None,
                    condition=i.condition,
                )
            )
        return out

    def get(self, item_id: str) -> Item:
        if item_id not in self.items:
            raise NotFound(item_id)
        return self.items[item_id]
