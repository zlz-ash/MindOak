from __future__ import annotations

import unittest

from pydantic import ValidationError

from app.core.llm_client import LLMClientConfig
from app.core.llm_models import ExtractionResult, PatchSuggestionResponse


class LLMModelsTests(unittest.TestCase):
    def test_extraction_result_validates_structured_payload(self) -> None:
        result = ExtractionResult.model_validate(
            {
                "generated_title": "Cognitive Load",
                "knowledge_family": "General",
                "summary": "A note about cognitive load.",
                "basic_knowledge_points": ["Working memory is limited."],
                "reasoning_points": ["This may explain learning difficulty."],
                "what_it_is": "A concept about mental effort.",
                "why_it_matters": "It explains learning difficulty.",
                "how_to_use": ["Use it to evaluate information density."],
                "related_notes": ["Working Memory"],
                "relationship_notes": ["It depends on working memory limits."],
                "merge_strategy": "replace_note",
                "best_target_note": "Working Memory",
            }
        )

        self.assertEqual(result.basic_knowledge_points[0], "Working memory is limited.")
        self.assertEqual(result.generated_title, "Cognitive Load")
        self.assertEqual(result.knowledge_family, "General")
        self.assertEqual(result.what_it_is, "A concept about mental effort.")
        self.assertEqual(result.related_notes[0], "Working Memory")
        self.assertEqual(result.best_target_note, "Working Memory")

    def test_patch_suggestion_response_rejects_invalid_patch_items(self) -> None:
        with self.assertRaises(ValidationError):
            PatchSuggestionResponse.model_validate(
                {
                    "patches": [
                        {
                            "op": "replace_section",
                            "target_note": "Knowledge/Basic/Cognitive Load.md",
                            "reason": "missing content and section",
                        }
                    ]
                }
            )

    def test_llm_client_config_tracks_proxy_settings(self) -> None:
        config = LLMClientConfig(
            provider="deepseek",
            model="deepseek-chat",
            api_key="secret",
            proxy_url="http://127.0.0.1:7890",
        )

        self.assertEqual(config.proxy_url, "http://127.0.0.1:7890")


if __name__ == "__main__":
    unittest.main()
