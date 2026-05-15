from __future__ import annotations

import unittest

from pydantic import ValidationError

from app.core.models import NoteKind, PatchCandidate, PatchOperation
from app.core.template_parser import empty_sections, extract_sections, missing_sections, parse_note


class TemplateParserTests(unittest.TestCase):
    def test_parse_reading_note_allows_missing_optional_sections(self) -> None:
        markdown = """---
note_kind: reading
reading_type: web_article
title: Sample Note
topics:
  - ai
related_maps:
---
# Sample Note

## Summary

Short summary.

## Core Claims

- claim
"""
        parsed = parse_note(markdown)
        self.assertEqual(parsed.frontmatter.note_kind, NoteKind.READING)
        self.assertEqual(parsed.sections["Summary"], "Short summary.")
        self.assertEqual(parsed.frontmatter.related_maps, [])
        self.assertEqual(
            missing_sections(parsed, ["Summary", "Core Claims", "Questions"]),
            ["Questions"],
        )

    def test_empty_sections_are_reported(self) -> None:
        markdown = """---
note_kind: basic_knowledge
knowledge_type: concept
title: Cognitive Load
---
# Cognitive Load

## One-sentence Claim

## Explanation

Working memory is limited.
"""
        parsed = parse_note(markdown)
        self.assertEqual(empty_sections(parsed), ["One-sentence Claim"])

    def test_extract_sections_uses_heading_anchors(self) -> None:
        sections = extract_sections(
            "# Title\n\n## Summary\n\nA\n\n## Examples\n\nB\n"
        )
        self.assertEqual(sections["Summary"], "A")
        self.assertEqual(sections["Examples"], "B")


class PatchCandidateTests(unittest.TestCase):
    def test_append_section_requires_target_section_and_content(self) -> None:
        with self.assertRaises(ValidationError):
            PatchCandidate.model_validate(
                {
                    "op": PatchOperation.APPEND_SECTION,
                    "target_note": "Knowledge/Basic/Cognitive Load.md",
                    "reason": "test",
                }
            )

    def test_delete_section_rejects_content(self) -> None:
        with self.assertRaises(ValidationError):
            PatchCandidate.model_validate(
                {
                    "op": PatchOperation.DELETE_SECTION,
                    "target_note": "Knowledge/Basic/Cognitive Load.md",
                    "target_section": "Examples",
                    "content": "should not exist",
                    "reason": "test",
                }
            )

    def test_create_note_accepts_minimum_fields(self) -> None:
        patch = PatchCandidate.model_validate(
            {
                "op": PatchOperation.CREATE_NOTE,
                "target_note": "Knowledge/Basic/Cognitive Load.md",
                "content": "# Cognitive Load",
                "reason": "new atomic knowledge note",
            }
        )
        self.assertEqual(patch.conflict_policy.value, "manual")


if __name__ == "__main__":
    unittest.main()

