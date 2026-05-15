from __future__ import annotations

import unittest
from pathlib import Path
from uuid import uuid4

from app.core.vault_tree import VaultTreeBuilder


class VaultTreeBuilderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.vault_root = Path(f"D:/ash/backend/test-work/vault-tree-{uuid4().hex}/vault")
        (self.vault_root / "Knowledge" / "Tech" / "Redis" / "基础知识类").mkdir(parents=True, exist_ok=True)
        (self.vault_root / "MOCs").mkdir(parents=True, exist_ok=True)
        (self.vault_root / "Knowledge" / "Tech" / "Redis" / "基础知识类" / "缓存淘汰策略.md").write_text(
            "---\n"
            "note_kind: basic_knowledge\n"
            "knowledge_type: concept\n"
            "domain_root: tech\n"
            "knowledge_family: Redis\n"
            "note_class: fundamental\n"
            "title: 缓存淘汰策略\n"
            "---\n"
            "# 缓存淘汰策略\n",
            encoding="utf-8",
        )
        (self.vault_root / "MOCs" / "Agent 开发.md").write_text("# Agent 开发\n", encoding="utf-8")
        self.builder = VaultTreeBuilder()

    def test_build_returns_nested_tree_with_markdown_kinds(self) -> None:
        tree = self.builder.build(self.vault_root)

        self.assertEqual(tree.kind, "folder")
        knowledge_node = next(child for child in tree.children if child.name == "Knowledge")
        tech_node = next(child for child in knowledge_node.children if child.name == "Tech")
        redis_node = next(child for child in tech_node.children if child.name == "Redis")
        fundamental_node = next(child for child in redis_node.children if child.name == "基础知识类")
        note_node = next(child for child in fundamental_node.children if child.name == "缓存淘汰策略.md")
        self.assertEqual(note_node.kind, "tech_fundamental")
        self.assertEqual(note_node.title, "缓存淘汰策略")


if __name__ == "__main__":
    unittest.main()
