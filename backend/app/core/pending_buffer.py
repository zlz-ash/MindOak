from __future__ import annotations

import json
from datetime import datetime, timezone
from enum import StrEnum
from pathlib import Path
from uuid import uuid4

from pydantic import BaseModel, Field

from app.core.review_scope import ReviewScope
from app.core.source_models import SourceKind


DEFAULT_BUFFER_PATH = Path("D:/ash/backend/test-work/buffer/pending-items.json")


class PendingStatus(StrEnum):
    QUEUED = "queued"
    SCOPED = "scoped"
    REVIEWED = "reviewed"
    APPLIED = "applied"
    REJECTED = "rejected"


class PendingBufferItem(BaseModel):
    id: str
    created_at: str
    updated_at: str
    source_kind: SourceKind
    source_title: str = ""
    raw_content: str
    source_url: str | None = None
    source_author: str | None = None
    status: PendingStatus = PendingStatus.QUEUED
    selection_scope: ReviewScope | None = None
    ai_title: str = ""
    suggested_action: str = ""
    target_note: str = ""
    review_snapshot: dict | None = None


class PendingBufferStore:
    def __init__(self, buffer_path: Path = DEFAULT_BUFFER_PATH) -> None:
        self.buffer_path = buffer_path

    def list_items(self, status: PendingStatus | None = None) -> list[PendingBufferItem]:
        items = self._load_all()
        if status is None:
            return items
        return [item for item in items if item.status == status]

    def get_item(self, item_id: str) -> PendingBufferItem:
        for item in self._load_all():
            if item.id == item_id:
                return item
        raise KeyError(item_id)

    def create_item(
        self,
        source_kind: SourceKind,
        raw_content: str,
        source_title: str = "",
        source_url: str | None = None,
        source_author: str | None = None,
    ) -> PendingBufferItem:
        now = self._now_iso()
        item = PendingBufferItem(
            id=uuid4().hex,
            created_at=now,
            updated_at=now,
            source_kind=source_kind,
            source_title=source_title,
            raw_content=raw_content,
            source_url=source_url,
            source_author=source_author,
        )
        items = self._load_all()
        items.insert(0, item)
        self._save_all(items)
        return item

    def update_item(self, item_id: str, **updates) -> PendingBufferItem:
        items = self._load_all()
        for index, item in enumerate(items):
            if item.id == item_id:
                updated = item.model_copy(
                    update={
                        **updates,
                        "updated_at": self._now_iso(),
                    }
                )
                items[index] = updated
                self._save_all(items)
                return updated
        raise KeyError(item_id)

    def _load_all(self) -> list[PendingBufferItem]:
        if not self.buffer_path.exists():
            return []
        payload = json.loads(self.buffer_path.read_text(encoding="utf-8"))
        return [PendingBufferItem.model_validate(item) for item in payload]

    def _save_all(self, items: list[PendingBufferItem]) -> None:
        self.buffer_path.parent.mkdir(parents=True, exist_ok=True)
        payload = [item.model_dump(mode="json") for item in items]
        self.buffer_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _now_iso(self) -> str:
        return datetime.now(timezone.utc).isoformat()
