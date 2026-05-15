from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from app.core.llm_client import DeepSeekDocumentToNotesClient, LLMClientConfig


class _FakeResponse:
    def __init__(self, payload: dict) -> None:
        self.payload = payload

    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None

    def read(self) -> bytes:
        return json.dumps(self.payload).encode("utf-8")


class DeepSeekDocumentToNotesClientTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = LLMClientConfig(
            provider="deepseek",
            model="deepseek-v4-flash",
            api_key="test-secret",
            base_url="https://api.deepseek.com",
            proxy_url=None,
            timeout_seconds=30,
        )

    def test_extract_document_to_notes_returns_structured_result_and_logs_latency(self) -> None:
        client = DeepSeekDocumentToNotesClient(self.config)
        fake_payload = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            {
                                "generated_title": "工作记忆",
                                "knowledge_family": "Java",
                                "summary": "工作记忆容量有限。",
                                "basic_knowledge_points": ["工作记忆容量是有限的。"],
                                "reasoning_points": ["这会提高理解复杂材料的难度。"],
                                "what_it_is": "它是主动处理信息时的容量限制。",
                                "why_it_matters": "它影响学习和注意力安排。",
                                "how_to_use": ["简化解释。"],
                                "related_notes": ["注意力"],
                                "relationship_notes": ["它与注意力分配直接相关。"],
                                "merge_strategy": "replace_note",
                                "best_target_note": "工作记忆",
                            },
                            ensure_ascii=False,
                        )
                    }
                }
            ],
            "usage": {
                "prompt_tokens": 120,
                "completion_tokens": 48,
                "total_tokens": 168,
            },
        }

        with patch("app.core.llm_client.urlopen", return_value=_FakeResponse(fake_payload)), patch(
            "app.core.llm_client.time.perf_counter",
            side_effect=[10.0, 10.25],
        ), self.assertLogs("ash_backend.core.llm_client", level="INFO") as captured:
            result = client.extract_document_to_notes(
                title="Attention Notes",
                normalized_text="Working memory is limited.\n\nDense material is harder to learn.",
                current_topic_map="[[MOCs/Learning]]",
                machine_notes=[],
            )

        self.assertEqual(result.generated_title, "工作记忆")
        self.assertEqual(result.knowledge_family, "Java")
        self.assertEqual(result.summary, "工作记忆容量有限。")
        self.assertEqual(result.related_notes, ["注意力"])
        self.assertEqual(result.best_target_note, "工作记忆")
        self.assertIn("llm request started", captured.output[0])
        self.assertTrue(any("elapsed_ms=250" in line for line in captured.output))
        self.assertTrue(any("total_tokens=168" in line for line in captured.output))

    def test_extract_document_to_notes_logs_failure_with_latency(self) -> None:
        client = DeepSeekDocumentToNotesClient(self.config)

        with patch("app.core.llm_client.urlopen", side_effect=RuntimeError("boom")), patch(
            "app.core.llm_client.time.perf_counter",
            side_effect=[20.0, 20.5],
        ), self.assertLogs("ash_backend.core.llm_client", level="ERROR") as captured:
            with self.assertRaises(RuntimeError):
                client.extract_document_to_notes(
                    title="Attention Notes",
                    normalized_text="Working memory is limited.",
                    current_topic_map=None,
                    machine_notes=[],
                )

        self.assertTrue(any("llm request failed" in line for line in captured.output))
        self.assertTrue(any("elapsed_ms=500" in line for line in captured.output))

    def test_payload_uses_chinese_prompt_and_knowledge_family_instructions(self) -> None:
        client = DeepSeekDocumentToNotesClient(self.config)

        payload = client._build_payload(
            title="Attention Notes",
            normalized_text="Working memory is limited.",
            current_topic_map="[[MOCs/Learning]]",
            machine_notes=[],
        )

        system_prompt = payload["messages"][0]["content"]
        self.assertIn("你正在帮助构建一个以 Obsidian 为核心的知识系统", system_prompt)
        self.assertIn("除专有名词外，必须使用中文", system_prompt)
        self.assertIn('"knowledge_family"', system_prompt)
        self.assertIn('"merge_strategy": "create_note 或 replace_note"', system_prompt)
        self.assertIn("best_target_note", system_prompt)


if __name__ == "__main__":
    unittest.main()
