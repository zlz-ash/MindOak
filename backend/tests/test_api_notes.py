from __future__ import annotations

import asyncio
import unittest

from app.api.notes import ParseNoteRequest, parse_note_endpoint
from app.main import app


class NotesApiTests(unittest.TestCase):
    def test_parse_note_endpoint_returns_sections(self) -> None:
        response = asyncio.run(
            parse_note_endpoint(
                ParseNoteRequest(
                    markdown_text="""---
note_kind: basic_knowledge
knowledge_type: concept
title: Cognitive Load
---
# Cognitive Load

## One-sentence Claim

Working memory is limited.
"""
                )
            )
        )

        payload = response.model_dump(mode="json")
        self.assertEqual(payload["frontmatter"]["title"], "Cognitive Load")
        self.assertIn("One-sentence Claim", payload["sections"])

    def test_notes_router_is_registered(self) -> None:
        paths = {route.path for route in app.routes}
        self.assertIn("/notes/parse", paths)


if __name__ == "__main__":
    unittest.main()
