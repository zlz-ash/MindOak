from __future__ import annotations

import unittest
from pathlib import Path
from uuid import uuid4

from app.core.llm_runtime import LLMRuntimeConfigError, load_llm_runtime_config


class LLMRuntimeConfigTests(unittest.TestCase):
    def setUp(self) -> None:
        self.work_root = Path(f"D:/ash/backend/test-work/llm-runtime-{uuid4().hex}")
        self.work_root.mkdir(parents=True, exist_ok=True)
        self.env_path = self.work_root / ".env"

    def test_load_llm_runtime_config_reads_deepseek_values(self) -> None:
        self.env_path.write_text(
            "\n".join(
                [
                    "DEEPSEEK_API_KEY=test-secret",
                    "DEEPSEEK_MODEL=deepseek-v4-flash",
                    "DEEPSEEK_BASE_URL=https://api.deepseek.com",
                ]
            ),
            encoding="utf-8",
        )

        config = load_llm_runtime_config(self.env_path)

        self.assertEqual(config.provider, "deepseek")
        self.assertEqual(config.model, "deepseek-v4-flash")
        self.assertEqual(config.api_key, "test-secret")
        self.assertEqual(config.base_url, "https://api.deepseek.com")
        self.assertIsNone(config.proxy_url)

    def test_load_llm_runtime_config_rejects_missing_api_key(self) -> None:
        self.env_path.write_text(
            "DEEPSEEK_MODEL=deepseek-v4-flash\n",
            encoding="utf-8",
        )

        with self.assertRaises(LLMRuntimeConfigError):
            load_llm_runtime_config(self.env_path)


if __name__ == "__main__":
    unittest.main()
