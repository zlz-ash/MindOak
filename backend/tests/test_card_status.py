from __future__ import annotations

import unittest

from app.core.card_status import CardStatusUpdater
from app.core.models import BasicKnowledgeFrontmatter, NoteKind


class CardStatusUpdaterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.updater = CardStatusUpdater()

    def test_mark_changed_basic_note_sets_generated_card_to_needs_review(self) -> None:
        frontmatter = BasicKnowledgeFrontmatter.model_validate(
            {
                "note_kind": NoteKind.BASIC_KNOWLEDGE,
                "knowledge_type": "concept",
                "title": "Cognitive Load",
                "card_status": "generated",
            }
        )

        updated = self.updater.mark_basic_note_changed(frontmatter)

        self.assertEqual(updated.card_status, "needs_review")

    def test_mark_changed_basic_note_keeps_none_status_as_none(self) -> None:
        frontmatter = BasicKnowledgeFrontmatter.model_validate(
            {
                "note_kind": NoteKind.BASIC_KNOWLEDGE,
                "knowledge_type": "concept",
                "title": "Cognitive Load",
                "card_status": "none",
            }
        )

        updated = self.updater.mark_basic_note_changed(frontmatter)

        self.assertEqual(updated.card_status, "none")

    def test_mark_changed_basic_note_is_idempotent_for_needs_review(self) -> None:
        frontmatter = BasicKnowledgeFrontmatter.model_validate(
            {
                "note_kind": NoteKind.BASIC_KNOWLEDGE,
                "knowledge_type": "concept",
                "title": "Cognitive Load",
                "card_status": "needs_review",
            }
        )

        updated = self.updater.mark_basic_note_changed(frontmatter)

        self.assertEqual(updated.card_status, "needs_review")


if __name__ == "__main__":
    unittest.main()

