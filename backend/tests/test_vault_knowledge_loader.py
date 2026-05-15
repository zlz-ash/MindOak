from __future__ import annotations

import unittest
from pathlib import Path
from uuid import uuid4

from app.core.vault_knowledge_loader import VaultKnowledgeLoader


class VaultKnowledgeLoaderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.vault_root = Path(f"D:/ash/backend/test-work/vault-loader-{uuid4().hex}/vault")
        (self.vault_root / "Knowledge" / "Tech" / "Spring" / "基础知识类").mkdir(parents=True, exist_ok=True)
        (self.vault_root / "Knowledge" / "Tech" / "Spring" / "基础知识类" / "工具调用.md").write_text(
            "---\n"
            "note_kind: basic_knowledge\n"
            "knowledge_type: concept\n"
            "domain_root: tech\n"
            "knowledge_family: Spring\n"
            "note_class: fundamental\n"
            "title: 工具调用\n"
            "related_notes:\n"
            "  - 结构化输出\n"
            "related_maps:\n"
            "  - MOCs/Agent 开发.md\n"
            "---\n"
            "# 工具调用\n\n"
            "## One-sentence Claim\n\n"
            "工具调用允许模型在链路中执行外部工具。\n\n"
            "## 具体用法\n\n"
            "- 在需要外部能力时调用工具。\n",
            encoding="utf-8",
        )
        self.loader = VaultKnowledgeLoader()

    def test_load_basic_notes_returns_retrieval_ready_notes(self) -> None:
        notes = self.loader.load_basic_notes(self.vault_root)

        self.assertEqual(len(notes), 1)
        self.assertEqual(notes[0].canonical_title, "工具调用")
        self.assertEqual(notes[0].human_note_path, "Knowledge/Tech/Spring/基础知识类/工具调用.md")
        self.assertEqual(notes[0].topic_maps, ["MOCs/Agent 开发.md"])
        self.assertIn("One-sentence Claim", notes[0].section_index)
        self.assertEqual(notes[0].related_notes, ["结构化输出"])


if __name__ == "__main__":
    unittest.main()
