from __future__ import annotations

import asyncio
import unittest
from pathlib import Path
from uuid import uuid4

from app.api.vault_map import ScopedMapRequest, get_scoped_map_endpoint, get_vault_tree_endpoint


class VaultMapApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.vault_root = Path(f"D:/ash/backend/test-work/vault-map-api-{uuid4().hex}/vault")
        (self.vault_root / "Knowledge" / "Tech" / "Redis" / "基础知识类").mkdir(parents=True, exist_ok=True)
        (self.vault_root / "Knowledge" / "Tech" / "Redis" / "基础知识类" / "缓存淘汰策略.md").write_text(
            "---\n"
            "note_kind: basic_knowledge\n"
            "knowledge_type: concept\n"
            "domain_root: tech\n"
            "knowledge_family: Redis\n"
            "note_class: fundamental\n"
            "title: 缓存淘汰策略\n"
            "related_maps:\n"
            "  - MOCs/缓存系统.md\n"
            "---\n"
            "# 缓存淘汰策略\n\n"
            "## One-sentence Claim\n\n"
            "缓存淘汰策略决定缓存满时哪些数据先离开。\n",
            encoding="utf-8",
        )

    def test_get_vault_tree_endpoint_returns_tree(self) -> None:
        tree = asyncio.run(get_vault_tree_endpoint(str(self.vault_root)))

        self.assertEqual(tree.kind, "folder")
        self.assertTrue(any(child.name == "Knowledge" for child in tree.children))

    def test_get_scoped_map_endpoint_returns_filtered_notes(self) -> None:
        scoped = asyncio.run(
            get_scoped_map_endpoint(
                ScopedMapRequest(
                    vault_root=str(self.vault_root),
                    scope={"type": "folder", "path": "Knowledge/Tech/Redis/基础知识类"},
                )
            )
        )

        self.assertEqual(len(scoped.notes), 1)
        self.assertEqual(scoped.notes[0].canonical_title, "缓存淘汰策略")


if __name__ == "__main__":
    unittest.main()
