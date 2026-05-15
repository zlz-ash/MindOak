from __future__ import annotations

import asyncio
import shutil
import unittest
import uuid
from pathlib import Path

from app.api.ingest import IngestPreviewRequest, ingest_preview_endpoint
from app.api.patches import ApplyPatchRequest, apply_patch_endpoint


class EndToEndWorkflowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture_root = Path("D:/ash/backend/test-fixtures/vault")
        self.work_root = Path(f"D:/ash/backend/test-work/{uuid.uuid4().hex}/vault")
        shutil.copytree(self.fixture_root, self.work_root)

    def test_text_source_can_flow_from_ingest_to_written_knowledge_note(self) -> None:
        ingest_result = asyncio.run(
            ingest_preview_endpoint(
                IngestPreviewRequest(
                    source_input={
                        "kind": "text",
                        "title": "Attention Flow",
                        "text": (
                            "Working memory is limited.\n\n"
                            "Attention suffers when too many items compete at once."
                        ),
                    },
                    current_topic_map="[[MOCs/Learning]]",
                    machine_notes=[],
                    vault_root=str(self.work_root),
                )
            )
        )

        patches = ingest_result.patch_suggestion.patches
        self.assertEqual(len(patches), 1)
        knowledge_patch = patches[0]

        knowledge_apply = asyncio.run(
            apply_patch_endpoint(
                ApplyPatchRequest(vault_root=str(self.work_root), patch=knowledge_patch)
            )
        )

        self.assertTrue(knowledge_apply.applied)

        knowledge_path = self.work_root / Path(knowledge_patch.target_note)
        self.assertTrue(knowledge_path.exists())
        self.assertTrue(str(knowledge_path).count("基础知识类") >= 1)
        knowledge_text = knowledge_path.read_text(encoding="utf-8")
        self.assertIn("domain_root: tech", knowledge_text)
        self.assertIn("note_class: fundamental", knowledge_text)
        self.assertIn("## 使用流程", knowledge_text)
        self.assertIn("## 具体用法", knowledge_text)
        self.assertNotIn("Attention suffers when too many items compete at once.", knowledge_text)
        self.assertIsNotNone(knowledge_apply.generated_machine_note)


if __name__ == "__main__":
    unittest.main()
