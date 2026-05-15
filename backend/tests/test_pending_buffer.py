from __future__ import annotations

import unittest
from pathlib import Path
from uuid import uuid4

from app.core.pending_buffer import PendingBufferStore, PendingStatus
from app.core.review_scope import ReviewScope


class PendingBufferStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.buffer_path = Path(f"D:/ash/backend/test-work/buffer-tests-{uuid4().hex}/pending-items.json")
        self.store = PendingBufferStore(self.buffer_path)

    def test_create_and_list_items(self) -> None:
        item = self.store.create_item(
            source_kind="text",
            source_title="",
            raw_content="hello world",
        )

        items = self.store.list_items()
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].id, item.id)
        self.assertEqual(items[0].status, PendingStatus.QUEUED)

    def test_update_item_persists_scope_and_status(self) -> None:
        item = self.store.create_item(source_kind="text", raw_content="hello world")

        updated = self.store.update_item(
            item.id,
            status=PendingStatus.REVIEWED,
            selection_scope=ReviewScope(type="note", path="Knowledge/Basic/工具调用.md"),
            ai_title="工具调用",
        )

        reloaded = self.store.get_item(item.id)
        self.assertEqual(updated.status, PendingStatus.REVIEWED)
        self.assertEqual(reloaded.selection_scope.path, "Knowledge/Basic/工具调用.md")
        self.assertEqual(reloaded.ai_title, "工具调用")


if __name__ == "__main__":
    unittest.main()
