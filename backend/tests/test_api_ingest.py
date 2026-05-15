from __future__ import annotations

import asyncio
import unittest
from unittest.mock import patch

from app.api.ingest import IngestPreviewRequest, ingest_preview_endpoint
from app.core.llm_models import ExtractionResult, PatchSuggestionResponse
from app.core.models import PatchCandidate
from app.core.orchestrator import IngestOrchestrationResult
from app.core.retrieval import RetrievalBundle
from app.main import app


class IngestApiTests(unittest.TestCase):
    def test_ingest_preview_endpoint_returns_candidates(self) -> None:
        fake_response = IngestOrchestrationResult(
            normalized_text="Working memory is limited.\n\nThis affects attention.",
            retrieval_bundle=RetrievalBundle(
                current_topic_map="[[MOCs/Learning]]",
                machine_notes=[],
            ),
            extraction=ExtractionResult(
                summary="工作记忆容量有限。",
                basic_knowledge_points=["工作记忆容量是有限的。"],
                reasoning_points=["这会影响注意力分配。"],
                what_it_is="它描述了短时主动处理信息的容量限制。",
                why_it_matters="它影响学习和理解效率。",
                how_to_use=["分步呈现内容。"],
                related_notes=["注意力"],
                relationship_notes=["它与[[注意力]]紧密相关。"],
                merge_strategy="create_note",
                best_target_note="",
            ),
            patch_suggestion=PatchSuggestionResponse(
                patches=[
                    PatchCandidate(
                        op="create_note",
                        target_note="Knowledge/Basic/Attention Notes.md",
                        content="# Attention Notes",
                        reason="Create knowledge note",
                    )
                ]
            ),
        )

        with patch("app.api.ingest.IngestOrchestrator") as orchestrator_cls:
            orchestrator_cls.return_value.orchestrate.return_value = fake_response
            response = asyncio.run(
                ingest_preview_endpoint(
                    IngestPreviewRequest(
                        source_input={
                            "kind": "text",
                            "title": "Attention Notes",
                            "text": "Working memory is limited.\n\nThis affects attention.",
                        },
                        current_topic_map="[[MOCs/Learning]]",
                        machine_notes=[],
                    )
                )
            )

        payload = response.model_dump(mode="json")
        self.assertEqual(payload["extraction"]["summary"], "工作记忆容量有限。")
        self.assertEqual(payload["patch_suggestion"]["patches"][0]["op"], "create_note")

    def test_ingest_router_is_registered(self) -> None:
        paths = {route.path for route in app.routes}
        self.assertIn("/ingest/preview", paths)

    def test_ingest_preview_loads_existing_notes_and_passes_vault_root(self) -> None:
        fake_response = IngestOrchestrationResult(
            normalized_text="Working memory is limited.",
            retrieval_bundle=RetrievalBundle(current_topic_map=None, machine_notes=[]),
            extraction=ExtractionResult(summary="ok"),
            patch_suggestion=PatchSuggestionResponse(patches=[]),
        )

        with patch("app.api.ingest.VaultKnowledgeLoader") as loader_cls, patch(
            "app.api.ingest.IngestOrchestrator"
        ) as orchestrator_cls:
            loader_cls.return_value.load_basic_notes.return_value = [
                {
                    "canonical_title": "工具调用",
                    "summary": "工具调用允许模型执行外部动作。",
                    "human_note_path": "Knowledge/Basic/工具调用.md",
                    "section_index": ["One-sentence Claim"],
                    "related_notes": [],
                    "source_notes": [],
                }
            ]
            orchestrator_cls.return_value.orchestrate.return_value = fake_response

            asyncio.run(
                ingest_preview_endpoint(
                    IngestPreviewRequest(
                        source_input={
                            "kind": "text",
                            "title": "Attention Notes",
                            "text": "Working memory is limited.",
                        },
                        current_topic_map=None,
                        machine_notes=[],
                        vault_root="D:/ash/backend/test-fixtures/vault",
                    )
                )
            )

        orchestrator_cls.return_value.orchestrate.assert_called_once()
        called_kwargs = orchestrator_cls.return_value.orchestrate.call_args.kwargs
        self.assertEqual(len(called_kwargs["machine_notes"]), 1)
        self.assertEqual(called_kwargs["vault_root"], "D:/ash/backend/test-fixtures/vault")


if __name__ == "__main__":
    unittest.main()
