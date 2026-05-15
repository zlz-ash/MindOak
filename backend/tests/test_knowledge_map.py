from __future__ import annotations

import unittest
from pathlib import Path
from uuid import uuid4

from app.core.knowledge_map import KnowledgeMapBuilder
from app.core.review_scope import ReviewScope


class KnowledgeMapBuilderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.vault_root = Path(f"D:/ash/backend/test-work/knowledge-map-{uuid4().hex}/vault")
        (self.vault_root / "Knowledge" / "Basic").mkdir(parents=True, exist_ok=True)
        (self.vault_root / "Knowledge" / "Basic" / "工具调用.md").write_text(
            "---\n"
            "note_kind: basic_knowledge\n"
            "knowledge_type: concept\n"
            "title: 工具调用\n"
            "related_maps:\n"
            "  - MOCs/Agent 开发.md\n"
            "related_notes:\n"
            "  - 结构化输出\n"
            "---\n"
            "# 工具调用\n\n"
            "## One-sentence Claim\n\n"
            "工具调用允许模型执行外部动作。\n",
            encoding="utf-8",
        )
        (self.vault_root / "Knowledge" / "Basic" / "结构化输出.md").write_text(
            "---\n"
            "note_kind: basic_knowledge\n"
            "knowledge_type: concept\n"
            "title: 结构化输出\n"
            "related_maps:\n"
            "  - MOCs/Agent 开发.md\n"
            "---\n"
            "# 结构化输出\n\n"
            "## One-sentence Claim\n\n"
            "结构化输出约束模型结果形状。\n",
            encoding="utf-8",
        )
        self.builder = KnowledgeMapBuilder()

    def test_build_returns_scoped_notes(self) -> None:
        result = self.builder.build(
            self.vault_root,
            ReviewScope(type="topic_map", path="MOCs/Agent 开发.md"),
        )

        self.assertEqual(result.scope.path, "MOCs/Agent 开发.md")
        self.assertEqual(len(result.notes), 2)


if __name__ == "__main__":
    unittest.main()
