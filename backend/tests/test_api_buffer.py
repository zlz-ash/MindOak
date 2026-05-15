from __future__ import annotations

import asyncio
import unittest
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch

from app.api.buffer import (
    CreatePendingItemRequest,
    ReviewPlanRequest,
    UpdatePendingStatusRequest,
    create_buffer_item_endpoint,
    get_buffer_item_endpoint,
    list_buffer_items_endpoint,
    plan_buffer_item_endpoint,
    update_buffer_item_status_endpoint,
)
from app.core.llm_models import ExtractionResult, PatchSuggestionResponse
from app.core.models import PatchCandidate
from app.core.orchestrator import IngestOrchestrationResult
from app.core.pending_buffer import PendingBufferStore, PendingStatus
from app.core.retrieval import RetrievalBundle


class BufferApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.work_root = Path(f"D:/ash/backend/test-work/buffer-api-{uuid4().hex}")
        self.work_root.mkdir(parents=True, exist_ok=True)
        self.buffer_path = self.work_root / "pending-items.json"
        self.buffer_store = PendingBufferStore(self.buffer_path)
        self.vault_root = self.work_root / "vault"
        (self.vault_root / "Knowledge" / "Tech" / "Spring" / "基础知识类").mkdir(parents=True, exist_ok=True)
        (self.vault_root / "Knowledge" / "Tech" / "Spring" / "基础知识类" / "工具调用.md").write_text(
            "---\n"
            "note_kind: basic_knowledge\n"
            "knowledge_type: concept\n"
            "domain_root: tech\n"
            "knowledge_family: Spring\n"
            "note_class: fundamental\n"
            "title: 工具调用\n"
            "---\n"
            "# 工具调用\n\n"
            "## One-sentence Claim\n\n"
            "工具调用允许模型执行外部动作。\n",
            encoding="utf-8",
        )

    def test_create_list_get_and_update_buffer_item(self) -> None:
        with patch("app.api.buffer.buffer_store", self.buffer_store):
            created = asyncio.run(
                create_buffer_item_endpoint(
                    CreatePendingItemRequest(source_kind="text", raw_content="hello buffer")
                )
            )
            items = asyncio.run(list_buffer_items_endpoint())
            loaded = asyncio.run(get_buffer_item_endpoint(created.id))
            updated = asyncio.run(
                update_buffer_item_status_endpoint(
                    created.id,
                    UpdatePendingStatusRequest(status=PendingStatus.REJECTED),
                )
            )

        self.assertEqual(len(items), 1)
        self.assertEqual(loaded.id, created.id)
        self.assertEqual(updated.status, PendingStatus.REJECTED)

    def test_plan_buffer_item_uses_scope_and_updates_review_state(self) -> None:
        with patch("app.api.buffer.buffer_store", self.buffer_store):
            created = asyncio.run(
                create_buffer_item_endpoint(
                    CreatePendingItemRequest(
                        source_kind="text",
                        raw_content="Tool calling lets the model invoke external capabilities.",
                    )
                )
            )
            fake_result = IngestOrchestrationResult(
                normalized_text="Tool calling lets the model invoke external capabilities.",
                retrieval_bundle=RetrievalBundle(current_topic_map=None, machine_notes=[]),
                extraction=ExtractionResult(
                    generated_title="工具调用",
                    knowledge_family="Spring",
                    summary="工具调用允许模型调用外部能力。",
                ),
                patch_suggestion=PatchSuggestionResponse(
                    patches=[
                        PatchCandidate(
                            op="replace_note",
                            target_note="Knowledge/Tech/Spring/基础知识类/工具调用.md",
                            content="# 工具调用",
                            reason="merge",
                        )
                    ]
                ),
            )
            with patch("app.api.buffer.IngestOrchestrator") as orchestrator_cls:
                orchestrator_cls.return_value.orchestrate.return_value = fake_result
                response = asyncio.run(
                    plan_buffer_item_endpoint(
                        created.id,
                        ReviewPlanRequest(
                            scope={"type": "note", "path": "Knowledge/Tech/Spring/基础知识类/工具调用.md"},
                            vault_root=str(self.vault_root),
                        ),
                    )
                )

        self.assertEqual(response.pending_item.status, PendingStatus.REVIEWED)
        self.assertEqual(response.pending_item.selection_scope.path, "Knowledge/Tech/Spring/基础知识类/工具调用.md")
        self.assertEqual(response.pending_item.ai_title, "工具调用")
        self.assertEqual(len(response.planned_result.patch_suggestion.patches), 1)


if __name__ == "__main__":
    unittest.main()
