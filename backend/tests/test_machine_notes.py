from __future__ import annotations

import unittest

from app.core.machine_notes import MachineNoteGenerator
from app.core.template_parser import parse_note


class MachineNoteGeneratorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.markdown = """---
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

## Related

- [[Working Memory]]
"""
        self.parsed = parse_note(self.markdown)
        self.generator = MachineNoteGenerator()

    def test_generate_machine_note_includes_section_index_and_links(self) -> None:
        generated = self.generator.generate(
            parsed_note=self.parsed,
            human_note_path="Knowledge/Basic/Cognitive Load.md",
        )

        self.assertEqual(generated.frontmatter.note_kind, "machine")
        self.assertEqual(generated.frontmatter.human_note_path, "Knowledge/Basic/Cognitive Load.md")
        self.assertIn("One-sentence Claim", generated.body)
        self.assertIn("[[MOCs/Learning]]", generated.body)
        self.assertIn("[[Working Memory]]", generated.body)

    def test_generate_machine_note_is_idempotent_for_same_input(self) -> None:
        first = self.generator.generate(
            parsed_note=self.parsed,
            human_note_path="Knowledge/Basic/Cognitive Load.md",
        )
        second = self.generator.generate(
            parsed_note=self.parsed,
            human_note_path="Knowledge/Basic/Cognitive Load.md",
        )

        self.assertEqual(first.model_dump(), second.model_dump())

    def test_generate_machine_note_summary_prefers_one_sentence_claim(self) -> None:
        generated = self.generator.generate(
            parsed_note=self.parsed,
            human_note_path="Knowledge/Basic/Cognitive Load.md",
        )

        self.assertIn("Working memory is limited.", generated.body)


if __name__ == "__main__":
    unittest.main()

