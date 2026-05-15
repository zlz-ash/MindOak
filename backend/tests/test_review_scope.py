from __future__ import annotations

import unittest

from app.core.retrieval import RetrievedMachineNote
from app.core.review_scope import ReviewScope, ReviewScopeResolver


class ReviewScopeResolverTests(unittest.TestCase):
    def setUp(self) -> None:
        self.notes = [
            RetrievedMachineNote(
                canonical_title="工具调用",
                summary="工具调用允许模型执行外部动作。",
                human_note_path="Knowledge/Basic/工具调用.md",
                topic_maps=["MOCs/Agent 开发.md"],
                related_notes=["结构化输出"],
            ),
            RetrievedMachineNote(
                canonical_title="结构化输出",
                summary="结构化输出约束模型结果形状。",
                human_note_path="Knowledge/Basic/结构化输出.md",
                topic_maps=["MOCs/Agent 开发.md"],
            ),
            RetrievedMachineNote(
                canonical_title="认知负荷",
                summary="认知负荷影响理解成本。",
                human_note_path="Knowledge/Basic/认知负荷.md",
                topic_maps=["MOCs/Learning.md"],
            ),
        ]
        self.resolver = ReviewScopeResolver()

    def test_folder_scope_filters_by_path_prefix(self) -> None:
        notes = self.resolver.filter_notes(self.notes, ReviewScope(type="folder", path="Knowledge/Basic"))
        self.assertEqual(len(notes), 3)

    def test_note_scope_includes_selected_note_and_related_notes(self) -> None:
        notes = self.resolver.filter_notes(
            self.notes,
            ReviewScope(type="note", path="Knowledge/Basic/工具调用.md"),
        )
        self.assertEqual({note.canonical_title for note in notes}, {"工具调用", "结构化输出"})

    def test_topic_map_scope_filters_by_topic_map(self) -> None:
        notes = self.resolver.filter_notes(
            self.notes,
            ReviewScope(type="topic_map", path="MOCs/Agent 开发.md"),
        )
        self.assertEqual({note.canonical_title for note in notes}, {"工具调用", "结构化输出"})


if __name__ == "__main__":
    unittest.main()
