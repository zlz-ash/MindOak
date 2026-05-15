from __future__ import annotations

import unittest

from app.core.machine_notes import MachineNoteGenerator
from app.core.retrieval import RetrievalBuilder
from app.core.template_parser import parse_note


class RetrievalBuilderTests(unittest.TestCase):
    def setUp(self) -> None:
        parsed = parse_note(
            """---
note_kind: basic_knowledge
knowledge_type: concept
title: Cognitive Load
topics:
  - learning
related_maps:
  - "[[MOCs/Learning]]"
related_notes:
  - "[[Working Memory]]"
source_notes:
  - "[[Sources/Cognitive Load Source]]"
---
# Cognitive Load

## One-sentence Claim

Working memory is limited.

## Explanation

Cognitive load shapes how much information can be handled at once.
"""
        )
        self.machine_note = MachineNoteGenerator().generate(
            parsed_note=parsed,
            human_note_path="Knowledge/Basic/Cognitive Load.md",
        )
        self.builder = RetrievalBuilder()

    def test_build_bundle_prioritizes_topic_maps_and_related_machine_notes(self) -> None:
        bundle = self.builder.build(
            current_topic_map="[[MOCs/Learning]]",
            machine_notes=[self.machine_note],
        )

        self.assertEqual(bundle.current_topic_map, "[[MOCs/Learning]]")
        self.assertEqual(bundle.machine_notes[0].canonical_title, "Cognitive Load")
        self.assertEqual(bundle.machine_notes[0].human_note_path, "Knowledge/Basic/Cognitive Load.md")
        self.assertIn("One-sentence Claim", bundle.machine_notes[0].section_index)

    def test_build_bundle_tolerates_missing_optional_context(self) -> None:
        bundle = self.builder.build(
            current_topic_map=None,
            machine_notes=[],
        )

        self.assertIsNone(bundle.current_topic_map)
        self.assertEqual(bundle.machine_notes, [])


if __name__ == "__main__":
    unittest.main()
