from __future__ import annotations

import json
import time
from typing import Any
from urllib.request import Request, urlopen

from pydantic import BaseModel, ConfigDict

from app.core.llm_models import ExtractionResult
from app.core.logging_config import get_logger

DOCUMENT_TO_NOTES_SYSTEM_PROMPT = """
你正在帮助构建一个以 Obsidian 为核心的知识系统。请把用户提供的文档整理成适合人类阅读和后续知识加工的笔记，并严格返回 JSON。
你必须返回一个 JSON 对象，并且只能包含以下键：
{
  "generated_title": "AI 生成的知识笔记标题",
  "knowledge_family": "技术知识类，例如 Java、Redis、Spring、Kafka",
  "summary": "一小段摘要",
  "basic_knowledge_points": ["稳定事实或概念", "稳定事实或概念"],
  "reasoning_points": ["解释、推断或暂时性判断", "解释、推断或暂时性判断"],
  "what_it_is": "它是什么",
  "why_it_matters": "为什么需要它，或者它解决什么问题",
  "how_to_use": ["先做什么", "再做什么"],
  "related_notes": ["相关知识点标题", "相关知识点标题"],
  "relationship_notes": ["它与其他知识点的关系说明", "它与其他知识点的关系说明"],
  "merge_strategy": "create_note 或 replace_note",
  "best_target_note": "若应并入已有知识点，则填写现有笔记标题，否则为空字符串"
}

规则：
- 返回内容必须是合法 JSON。
- 除专有名词外，必须使用中文。
- `summary` 要简短、顺畅、适合直接进入人类笔记。
- `generated_title` 要适合作为 Obsidian 知识笔记标题；除专有名词外优先使用中文。
- `knowledge_family` 用来决定这篇技术基础知识应该落到哪个知识类目录；如果无法明确判断，返回 `General`。
- `basic_knowledge_points` 只保留可复用、相对稳定的知识，不要混入猜测。
- `reasoning_points` 用来放解释、推断、暂时性理解或不完全确定的判断。
- `what_it_is` 要直接回答“这是什么”。
- `why_it_matters` 要直接回答“为什么要有这个”或“为什么值得理解它”。
- `how_to_use` 要按步骤给出可操作、可实践的用法。
- `related_notes` 要尽量给出适合作为 Obsidian 笔记标题的知识点名称；除专有名词外优先用中文。
- `relationship_notes` 要说明它与相关知识点的联系，并尽量使用 `[[知识点]]` 形式建立关系。
- 如果用户文档与已有知识点表达的是同一个核心知识点，应返回 `merge_strategy="replace_note"`，并在 `best_target_note` 中填写最合适的现有笔记标题。
- 只有当内容明确是新的、不能并入已有知识点时，才返回 `merge_strategy="create_note"`。
- 不要输出 markdown 代码块，不要输出 JSON 之外的任何说明。
- 如果某个字段信息不足，返回空字符串或空数组。
""".strip()


class LLMClientConfig(BaseModel):
    model_config = ConfigDict(extra="ignore")

    provider: str
    model: str
    api_key: str
    base_url: str = "https://api.deepseek.com"
    proxy_url: str | None = None
    timeout_seconds: int = 60


class DeepSeekDocumentToNotesClient:
    def __init__(self, config: LLMClientConfig) -> None:
        self.config = config
        self.logger = get_logger("core.llm_client")

    def extract_document_to_notes(
        self,
        title: str,
        normalized_text: str,
        current_topic_map: str | None,
        machine_notes: list[Any],
    ) -> ExtractionResult:
        payload = self._build_payload(
            title=title,
            normalized_text=normalized_text,
            current_topic_map=current_topic_map,
            machine_notes=machine_notes,
        )
        request = Request(
            url=f"{self.config.base_url.rstrip('/')}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        started_at = time.perf_counter()
        self.logger.info(
            "llm request started | provider=%s | model=%s | prompt=document_to_notes | input_chars=%s | topic_map=%s | machine_notes=%s",
            self.config.provider,
            self.config.model,
            len(normalized_text),
            bool(current_topic_map),
            len(machine_notes),
        )

        try:
            with urlopen(request, timeout=self.config.timeout_seconds) as response:
                response_payload = json.loads(response.read().decode("utf-8"))

            content = (
                response_payload.get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
                .strip()
            )
            if not content:
                raise ValueError("DeepSeek returned empty content for document_to_notes")

            result = ExtractionResult.model_validate(json.loads(content))
            usage = response_payload.get("usage", {})
            elapsed_ms = round((time.perf_counter() - started_at) * 1000)
            self.logger.info(
                "llm request completed | provider=%s | model=%s | prompt=document_to_notes | elapsed_ms=%s | input_chars=%s | output_chars=%s | prompt_tokens=%s | completion_tokens=%s | total_tokens=%s",
                self.config.provider,
                self.config.model,
                elapsed_ms,
                len(normalized_text),
                len(content),
                usage.get("prompt_tokens"),
                usage.get("completion_tokens"),
                usage.get("total_tokens"),
            )
            return result
        except Exception as error:
            elapsed_ms = round((time.perf_counter() - started_at) * 1000)
            self.logger.exception(
                "llm request failed | provider=%s | model=%s | prompt=document_to_notes | elapsed_ms=%s | input_chars=%s | error_type=%s",
                self.config.provider,
                self.config.model,
                elapsed_ms,
                len(normalized_text),
                type(error).__name__,
            )
            raise

    def _build_payload(
        self,
        title: str,
        normalized_text: str,
        current_topic_map: str | None,
        machine_notes: list[Any],
    ) -> dict[str, Any]:
        machine_note_context = []
        for note in machine_notes[:8]:
            canonical_title = getattr(note, "canonical_title", None)
            if canonical_title is None and hasattr(note, "frontmatter"):
                canonical_title = getattr(note.frontmatter, "canonical_title", None)
            summary = getattr(note, "summary", None)
            if summary is None and hasattr(note, "body"):
                summary = str(note.body)[:500]
            machine_note_context.append(
                {
                    "title": canonical_title or "Untitled Machine Note",
                    "summary": summary or "",
                }
            )

        user_prompt = json.dumps(
            {
                "task": "document_to_notes",
                "title": title,
                "current_topic_map": current_topic_map,
                "related_machine_notes": machine_note_context,
                "document_text": normalized_text,
            },
            ensure_ascii=False,
        )
        return {
            "model": self.config.model,
            "messages": [
                {"role": "system", "content": DOCUMENT_TO_NOTES_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {"type": "json_object"},
            "thinking": {"type": "disabled"},
            "max_tokens": 2048,
            "stream": False,
        }
