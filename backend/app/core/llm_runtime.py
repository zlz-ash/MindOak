from __future__ import annotations

import os
from pathlib import Path

from app.core.llm_client import LLMClientConfig

DEFAULT_LLM_ENV_PATH = Path("D:/ash/backend/.env")


class LLMRuntimeConfigError(ValueError):
    pass


def load_llm_runtime_config(env_path: Path = DEFAULT_LLM_ENV_PATH) -> LLMClientConfig:
    values = _read_env_file(env_path)
    values.update(
        {
            key: value
            for key, value in os.environ.items()
            if key in {"DEEPSEEK_API_KEY", "DEEPSEEK_MODEL", "DEEPSEEK_BASE_URL", "DEEPSEEK_TIMEOUT_SECONDS"}
        }
    )

    api_key = values.get("DEEPSEEK_API_KEY", "").strip()
    if not api_key:
        raise LLMRuntimeConfigError("DEEPSEEK_API_KEY is not configured")

    model = values.get("DEEPSEEK_MODEL", "deepseek-v4-flash").strip() or "deepseek-v4-flash"
    base_url = values.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com").strip() or "https://api.deepseek.com"
    timeout_seconds = int(values.get("DEEPSEEK_TIMEOUT_SECONDS", "60"))

    return LLMClientConfig(
        provider="deepseek",
        model=model,
        api_key=api_key,
        base_url=base_url,
        proxy_url=None,
        timeout_seconds=timeout_seconds,
    )


def _read_env_file(env_path: Path) -> dict[str, str]:
    if not env_path.exists():
        return {}

    values: dict[str, str] = {}
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values
