from __future__ import annotations

import re
from pathlib import Path

from pydantic import BaseModel

from app.core.llm_client import DeepSeekDocumentToNotesClient
from app.core.llm_models import ExtractionResult, PatchSuggestionResponse
from app.core.llm_runtime import load_llm_runtime_config
from app.core.logging_config import get_logger
from app.core.models import PatchCandidate
from app.core.retrieval import RetrievalBuilder, RetrievalBundle, RetrievedMachineNote
from app.core.source_models import SourceInput
from app.core.source_normalizer import SourceNormalizer


class IngestOrchestrationResult(BaseModel):
    normalized_text: str
    retrieval_bundle: RetrievalBundle
    extraction: ExtractionResult
    patch_suggestion: PatchSuggestionResponse


class IngestOrchestrator:
    def __init__(
        self,
        normalizer: SourceNormalizer | None = None,
        retrieval_builder: RetrievalBuilder | None = None,
        llm_client: DeepSeekDocumentToNotesClient | None = None,
    ) -> None:
        self.normalizer = normalizer or SourceNormalizer()
        self.retrieval_builder = retrieval_builder or RetrievalBuilder()
        self.llm_client = llm_client
        self.logger = get_logger("core.orchestrator")

    def orchestrate(
        self,
        source_input: SourceInput,
        current_topic_map: str | None,
        machine_notes: list,
        vault_root: str | None = None,
    ) -> IngestOrchestrationResult:
        self.logger.info(
            "orchestration started | title=%s | topic_map=%s | machine_notes=%s",
            source_input.title,
            current_topic_map,
            len(machine_notes),
        )
        normalized = self.normalizer.normalize(source_input)
        retrieval_bundle = self.retrieval_builder.build(current_topic_map, machine_notes)
        extraction = self._extract(
            title=source_input.title,
            normalized_text=normalized.normalized_text,
            current_topic_map=current_topic_map,
            machine_notes=machine_notes,
        )
        patch_suggestion = self._suggest_patches(
            title=source_input.title,
            extraction=extraction,
            machine_notes=retrieval_bundle.machine_notes,
            vault_root=vault_root,
        )
        result = IngestOrchestrationResult(
            normalized_text=normalized.normalized_text,
            retrieval_bundle=retrieval_bundle,
            extraction=extraction,
            patch_suggestion=patch_suggestion,
        )
        self.logger.info(
            "orchestration completed | normalized_chars=%s | machine_note_refs=%s | patch_count=%s",
            len(result.normalized_text),
            len(result.retrieval_bundle.machine_notes),
            len(result.patch_suggestion.patches),
        )
        return result

    def _extract(
        self,
        title: str,
        normalized_text: str,
        current_topic_map: str | None,
        machine_notes: list,
    ) -> ExtractionResult:
        client = self.llm_client or DeepSeekDocumentToNotesClient(load_llm_runtime_config())
        return client.extract_document_to_notes(
            title=title,
            normalized_text=normalized_text,
            current_topic_map=current_topic_map,
            machine_notes=machine_notes,
        )

    def _suggest_patches(
        self,
        title: str,
        extraction: ExtractionResult,
        machine_notes: list[RetrievedMachineNote],
        vault_root: str | None,
    ) -> PatchSuggestionResponse:
        target = self._select_target_note(title, extraction, machine_notes)
        suggested_title = extraction.generated_title.strip() or title.strip()
        note_title = target.canonical_title if target else (suggested_title or "Untitled Knowledge")
        note_content = self._render_knowledge_note(note_title, extraction)

        if target:
            target_note = target.human_note_path or f"Knowledge/Basic/{target.canonical_title}.md"
            self.logger.info(
                "knowledge merge selected | source_title=%s | target_note=%s | target_title=%s",
                title,
                target_note,
                target.canonical_title,
            )
            return PatchSuggestionResponse(
                patches=[
                    PatchCandidate(
                        op="replace_note",
                        target_note=target_note,
                        content=note_content,
                        reason="Merge ingested material into an existing knowledge note",
                    )
                ]
            )

        knowledge_family = self._resolve_knowledge_family(extraction, target)
        safe_stem = self._slugify_title(note_title)
        target_folder = f"Knowledge/Tech/{knowledge_family}/基础知识类"
        target_note = self._resolve_create_target(target_folder, safe_stem, vault_root)
        self.logger.info(
            "knowledge create selected | source_title=%s | target_note=%s | family=%s",
            title,
            target_note,
            knowledge_family,
        )
        return PatchSuggestionResponse(
            patches=[
                PatchCandidate(
                    op="create_note",
                    target_note=str(target_note).replace("\\", "/"),
                    content=note_content,
                    reason="Create a new technical fundamental knowledge note from ingested material",
                )
            ]
        )

    def _select_target_note(
        self,
        title: str,
        extraction: ExtractionResult,
        machine_notes: list[RetrievedMachineNote],
    ) -> RetrievedMachineNote | None:
        if not machine_notes:
            return None

        by_normalized_title = {
            self._normalize_key(note.canonical_title): note for note in machine_notes if note.canonical_title
        }

        explicit_targets = [
            extraction.best_target_note,
            title if extraction.merge_strategy == "replace_note" else "",
            *extraction.related_notes,
        ]
        for candidate_title in explicit_targets:
            normalized = self._normalize_key(candidate_title)
            if normalized and normalized in by_normalized_title:
                return by_normalized_title[normalized]

        best_score = 0
        best_note: RetrievedMachineNote | None = None
        for note in machine_notes:
            score = self._score_candidate(title, extraction, note)
            if score > best_score:
                best_score = score
                best_note = note

        return best_note if best_score >= 5 else None

    def _score_candidate(
        self,
        title: str,
        extraction: ExtractionResult,
        note: RetrievedMachineNote,
    ) -> int:
        score = 0
        title_key = self._normalize_key(title)
        note_key = self._normalize_key(note.canonical_title)
        summary_key = self._normalize_key(extraction.summary)
        what_key = self._normalize_key(extraction.what_it_is)

        if title_key and note_key and title_key == note_key:
            score += 8
        if title_key and note_key and (title_key in note_key or note_key in title_key):
            score += 4
        if note_key and (note_key in summary_key or note_key in what_key):
            score += 4

        for related in extraction.related_notes:
            if self._normalize_key(related) == note_key:
                score += 6

        note_tokens = self._tokenize(note.canonical_title)
        text_tokens = self._tokenize(" ".join([title, extraction.summary, extraction.what_it_is]))
        overlap = len(note_tokens & text_tokens)
        score += min(overlap, 3)
        return score

    def _render_knowledge_note(self, note_title: str, extraction: ExtractionResult) -> str:
        summary_line = extraction.summary.strip() or note_title
        what_it_is = extraction.what_it_is.strip() or summary_line
        why_it_matters = extraction.why_it_matters.strip() or "需要更多上下文来说明它的价值。"
        how_to_use_lines = extraction.how_to_use or ["需要结合具体场景补充更细的使用步骤。"]
        knowledge_family = extraction.knowledge_family.strip() or "General"

        relationship_lines: list[str] = []
        if extraction.related_notes:
            relationship_lines.extend(f"[[{note}]]" for note in extraction.related_notes)
        if extraction.relationship_notes:
            relationship_lines.extend(extraction.relationship_notes)
        if not relationship_lines:
            relationship_lines.append("暂未建立明确关系，后续需要结合已有知识库补充。")

        explanation_lines = extraction.basic_knowledge_points or [summary_line]
        reasoning_lines = extraction.reasoning_points or ["暂无补充推理。"]

        return (
            "---\n"
            "note_kind: basic_knowledge\n"
            "knowledge_type: concept\n"
            "domain_root: tech\n"
            f"knowledge_family: {knowledge_family}\n"
            "note_class: fundamental\n"
            f"title: {note_title}\n"
            "card_status: candidate\n"
            "---\n"
            f"# {note_title}\n\n"
            "## One-sentence Claim\n\n"
            f"{summary_line}\n\n"
            "## 是什么\n\n"
            f"{what_it_is}\n\n"
            "## 为什么要有这个\n\n"
            f"{why_it_matters}\n\n"
            "## 使用流程\n\n"
            f"{self._render_numbered_steps(how_to_use_lines)}\n\n"
            "## 具体用法\n\n"
            f"{self._render_bullets(how_to_use_lines)}\n\n"
            "## 解释与要点\n\n"
            f"{self._render_bullets(explanation_lines)}\n\n"
            "## 关系\n\n"
            f"{self._render_bullets(relationship_lines)}\n\n"
            "## 推理与补充理解\n\n"
            f"{self._render_bullets(reasoning_lines)}\n"
        )

    def _render_bullets(self, items: list[str]) -> str:
        cleaned = [item.strip() for item in items if item and item.strip()]
        if not cleaned:
            return "- 暂无内容。"
        return "\n".join(f"- {item}" for item in cleaned)

    def _render_numbered_steps(self, items: list[str]) -> str:
        cleaned = [item.strip() for item in items if item and item.strip()]
        if not cleaned:
            return "1. 暂无可用流程。"
        return "\n".join(f"{index}. {item}" for index, item in enumerate(cleaned, start=1))

    def _resolve_create_target(self, folder: str, safe_stem: str, vault_root: str | None) -> Path:
        relative_target = Path(folder) / f"{safe_stem}.md"
        if not vault_root:
            return relative_target
        return relative_target

    def _slugify_title(self, title: str) -> str:
        return re.sub(r"[^\w\- ]+", "", title).strip() or "Untitled Knowledge"

    def _resolve_knowledge_family(
        self,
        extraction: ExtractionResult,
        target: RetrievedMachineNote | None,
    ) -> str:
        family = extraction.knowledge_family.strip()
        if family:
            return family
        if target and target.human_note_path:
            match = re.match(r"Knowledge/Tech/([^/]+)/", target.human_note_path)
            if match:
                return match.group(1)
        return "General"

    def _normalize_key(self, value: str | None) -> str:
        if not value:
            return ""
        return re.sub(r"[\W_]+", "", value).casefold()

    def _tokenize(self, value: str) -> set[str]:
        if not value:
            return set()
        ascii_tokens = {token.casefold() for token in re.findall(r"[A-Za-z0-9]+", value)}
        cjk_tokens = {char for char in value if "\u4e00" <= char <= "\u9fff"}
        return ascii_tokens | cjk_tokens
