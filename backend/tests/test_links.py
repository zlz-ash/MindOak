from __future__ import annotations

import unittest
from pathlib import Path

from app.core.links import LinkValidator, ObsidianLink, extract_obsidian_links
from app.core.vault_paths import VaultPaths


class LinkExtractionTests(unittest.TestCase):
    def test_extract_obsidian_links_from_markdown(self) -> None:
        text = "See [[Working Memory]] and [[Cognitive Load#Examples|examples]]."

        links = extract_obsidian_links(text)

        self.assertEqual(
            links,
            [
                ObsidianLink(raw="[[Working Memory]]", note="Working Memory", section=None, alias=None),
                ObsidianLink(
                    raw="[[Cognitive Load#Examples|examples]]",
                    note="Cognitive Load",
                    section="Examples",
                    alias="examples",
                ),
            ],
        )


class LinkValidatorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.vault_root = Path("D:/ash/backend/test-fixtures/vault")
        self.validator = LinkValidator(VaultPaths(self.vault_root))

    def test_validate_links_accepts_existing_note_and_section(self) -> None:
        result = self.validator.validate_markdown_links(
            "Related: [[Working Memory]] and [[Working Memory#Explanation]]."
        )

        self.assertEqual(result.missing_note_links, [])
        self.assertEqual(result.missing_section_links, [])

    def test_validate_links_reports_missing_note_and_section(self) -> None:
        result = self.validator.validate_markdown_links(
            "Related: [[Missing Note]] and [[Working Memory#Missing Section]]."
        )

        self.assertEqual([link.note for link in result.missing_note_links], ["Missing Note"])
        self.assertEqual(
            [(link.note, link.section) for link in result.missing_section_links],
            [("Working Memory", "Missing Section")],
        )

    def test_find_backlinks_reports_impacted_links_for_changed_note(self) -> None:
        backlinks = self.validator.find_backlinks_for_note("Working Memory")

        self.assertTrue(
            any(link.source_note.endswith("MOCs/Learning.md") and link.link.note == "Working Memory" for link in backlinks)
        )

    def test_find_backlinks_reports_impacted_links_for_changed_section(self) -> None:
        backlinks = self.validator.find_backlinks_for_section("Working Memory", "Explanation")

        self.assertTrue(
            any(
                link.source_note.endswith("MOCs/Learning.md")
                and link.link.note == "Working Memory"
                and link.link.section == "Explanation"
                for link in backlinks
            )
        )


if __name__ == "__main__":
    unittest.main()

