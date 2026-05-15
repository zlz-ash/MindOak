from __future__ import annotations

import unittest

from app.core.source_models import SourceInput, SourceKind
from app.core.source_normalizer import SourceNormalizer


class SourceNormalizerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.normalizer = SourceNormalizer()

    def test_normalize_raw_text_input(self) -> None:
        source_input = SourceInput.model_validate(
            {
                "kind": SourceKind.TEXT,
                "title": "Attention Notes",
                "text": "  Line one.\n\nLine two.  ",
            }
        )

        normalized = self.normalizer.normalize(source_input)

        self.assertEqual(normalized.kind, SourceKind.TEXT)
        self.assertEqual(normalized.title, "Attention Notes")
        self.assertEqual(normalized.normalized_text, "Line one.\n\nLine two.")

    def test_normalize_web_source_prefers_main_content(self) -> None:
        source_input = SourceInput.model_validate(
            {
                "kind": SourceKind.WEB,
                "title": "Cognitive Load Article",
                "url": "https://example.com/article",
                "text": "Body paragraph one.\n\nBody paragraph two.",
                "source_author": "Example Author",
            }
        )

        normalized = self.normalizer.normalize(source_input)

        self.assertEqual(normalized.kind, SourceKind.WEB)
        self.assertEqual(normalized.url, "https://example.com/article")
        self.assertEqual(normalized.source_author, "Example Author")
        self.assertIn("Body paragraph one.", normalized.normalized_text)

    def test_normalized_source_can_render_raw_source_note(self) -> None:
        source_input = SourceInput.model_validate(
            {
                "kind": SourceKind.WEB,
                "title": "Cognitive Load Article",
                "url": "https://example.com/article",
                "text": "Body paragraph one.\n\nBody paragraph two.",
            }
        )

        normalized = self.normalizer.normalize(source_input)
        raw_note = self.normalizer.to_raw_source_note(normalized)

        self.assertIn("note_kind: source", raw_note)
        self.assertIn("https://example.com/article", raw_note)
        self.assertIn("Body paragraph one.", raw_note)


if __name__ == "__main__":
    unittest.main()

