from __future__ import annotations

import unittest

from app.core.llm_models import ExtractionResult
from app.core.orchestrator import IngestOrchestrator
from app.core.retrieval import RetrievedMachineNote
from app.core.source_models import SourceInput, SourceKind


class _FakeLLMClient:
    def __init__(self, extraction: ExtractionResult | None = None) -> None:
        self.extraction = extraction or ExtractionResult(
            generated_title="工作记忆",
            knowledge_family="Learning",
            summary="工作记忆容量有限。",
            basic_knowledge_points=["工作记忆一次只能稳定处理有限信息。"],
            reasoning_points=["信息同时过多时，理解成本会上升。"],
            what_it_is="它描述了人在短时间内主动处理信息时的容量上限。",
            why_it_matters="它决定了信息呈现方式是否会压垮理解过程。",
            how_to_use=["先拆小任务。", "再逐步呈现信息。"],
            related_notes=["注意力", "认知负荷"],
            relationship_notes=[
                "它会直接影响 [[注意力]] 的分配。",
                "它会改变 [[认知负荷]] 的强度。",
            ],
            merge_strategy="create_note",
            best_target_note="",
        )

    def extract_document_to_notes(
        self,
        title: str,
        normalized_text: str,
        current_topic_map: str | None,
        machine_notes: list,
    ) -> ExtractionResult:
        return self.extraction


class IngestOrchestratorTests(unittest.TestCase):
    def test_orchestrator_creates_a_technical_fundamental_note_for_new_content(self) -> None:
        orchestrator = IngestOrchestrator(llm_client=_FakeLLMClient())

        result = orchestrator.orchestrate(
            source_input=SourceInput(
                kind=SourceKind.TEXT,
                title="工作记忆",
                text="Working memory is limited.\n\nThis affects attention.",
            ),
            current_topic_map="[[MOCs/Learning]]",
            machine_notes=[],
        )

        self.assertEqual(result.extraction.summary, "工作记忆容量有限。")
        self.assertEqual(len(result.patch_suggestion.patches), 1)
        patch = result.patch_suggestion.patches[0]
        self.assertEqual(patch.op.value, "create_note")
        self.assertTrue(patch.target_note.startswith("Knowledge/Tech/Learning/基础知识类/"))
        self.assertIn("domain_root: tech", patch.content)
        self.assertIn("note_class: fundamental", patch.content)
        self.assertIn("## 使用流程", patch.content)
        self.assertIn("## 具体用法", patch.content)

    def test_orchestrator_updates_existing_note_when_model_selects_merge_target(self) -> None:
        extraction = ExtractionResult(
            generated_title="工具调用",
            knowledge_family="Spring",
            summary="工具调用允许模型借助外部能力完成任务。",
            basic_knowledge_points=["工具调用可以触发外部系统执行动作。"],
            reasoning_points=["它适合需要检索、计算或外部副作用的场景。"],
            what_it_is="它是一种让模型调用外部工具完成任务的机制。",
            why_it_matters="它让模型不再只靠文本猜测，而能真正连接外部能力。",
            how_to_use=["先定义工具输入输出。", "再在任务链路中决定何时调用。"],
            related_notes=["结构化输出"],
            relationship_notes=["它常与 [[结构化输出]] 一起使用。"],
            merge_strategy="replace_note",
            best_target_note="工具调用",
        )
        orchestrator = IngestOrchestrator(llm_client=_FakeLLMClient(extraction))

        result = orchestrator.orchestrate(
            source_input=SourceInput(
                kind=SourceKind.TEXT,
                title="Tool Call Advisor",
                text="Tool calling lets the model invoke external capabilities.",
            ),
            current_topic_map=None,
            machine_notes=[
                RetrievedMachineNote(
                    canonical_title="工具调用",
                    summary="工具调用允许模型触发外部工具。",
                    human_note_path="Knowledge/Tech/Spring/基础知识类/工具调用.md",
                    section_index=["One-sentence Claim", "解释与要点"],
                )
            ],
        )

        patch = result.patch_suggestion.patches[0]
        self.assertEqual(len(result.patch_suggestion.patches), 1)
        self.assertEqual(patch.op.value, "replace_note")
        self.assertEqual(patch.target_note, "Knowledge/Tech/Spring/基础知识类/工具调用.md")
        self.assertIn("knowledge_family: Spring", patch.content)
        self.assertIn("## 关系", patch.content)
        self.assertIn("[[结构化输出]]", patch.content)


if __name__ == "__main__":
    unittest.main()
