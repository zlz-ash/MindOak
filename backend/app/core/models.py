from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class NoteKind(StrEnum):
    READING = "reading"
    BASIC_KNOWLEDGE = "basic_knowledge"
    MACHINE = "machine"
    REASONING_KNOWLEDGE = "reasoning_knowledge"


class ReadingType(StrEnum):
    BOOK_CHAPTER = "book_chapter"
    ARTICLE_PAPER = "article_paper"
    WEB_ARTICLE = "web_article"
    LECTURE_VIDEO = "lecture_video"


class KnowledgeType(StrEnum):
    CONCEPT = "concept"
    MECHANISM = "mechanism"
    METHOD = "method"
    COMPARISON = "comparison"
    PRINCIPLE = "principle"


class ReasoningType(StrEnum):
    ANSWER = "answer"
    SYNTHESIS = "synthesis"
    HYPOTHESIS = "hypothesis"
    COMPARISON = "comparison"
    INTERPRETATION = "interpretation"


class DomainRoot(StrEnum):
    TECH = "tech"


class TechNoteClass(StrEnum):
    FUNDAMENTAL = "fundamental"
    ARCHITECTURE = "architecture"
    DESIGN_PRINCIPLE = "design_principle"


class PatchOperation(StrEnum):
    CREATE_NOTE = "create_note"
    REPLACE_NOTE = "replace_note"
    APPEND_SECTION = "append_section"
    REPLACE_SECTION = "replace_section"
    DELETE_SECTION = "delete_section"


class PatchConflictPolicy(StrEnum):
    MANUAL = "manual"


class PatchConflictError(StrEnum):
    TARGET_NOTE_MISSING = "target_note_missing"
    TARGET_SECTION_MISSING = "target_section_missing"
    TARGET_NOTE_EXISTS = "target_note_exists"
    EXPECTED_HASH_MISMATCH = "expected_hash_mismatch"


class BaseFrontmatter(BaseModel):
    model_config = ConfigDict(extra="allow")

    title: str | None = None
    created: str | None = None
    updated: str | None = None
    topics: list[str] = Field(default_factory=list)
    related_maps: list[str] = Field(default_factory=list)
    related_notes: list[str] = Field(default_factory=list)

    @field_validator("topics", "related_maps", "related_notes", mode="before")
    @classmethod
    def default_list(cls, value: Any) -> list[str]:
        if value in (None, ""):
            return []
        return value


class ReadingFrontmatter(BaseFrontmatter):
    note_kind: Literal[NoteKind.READING]
    reading_type: ReadingType
    source_title: str | None = None
    source_author: str | None = None
    source_url: str | None = None
    source_date: str | None = None
    status: str | None = None


class BasicKnowledgeFrontmatter(BaseFrontmatter):
    note_kind: Literal[NoteKind.BASIC_KNOWLEDGE]
    knowledge_type: KnowledgeType
    domain_root: DomainRoot | None = None
    knowledge_family: str | None = None
    note_class: TechNoteClass | None = None
    aliases: list[str] = Field(default_factory=list)
    status: str | None = None
    source_notes: list[str] = Field(default_factory=list)
    card_status: str | None = None

    @field_validator("aliases", "source_notes", mode="before")
    @classmethod
    def default_extra_lists(cls, value: Any) -> list[str]:
        if value in (None, ""):
            return []
        return value


class MachineFrontmatter(BaseModel):
    model_config = ConfigDict(extra="allow")

    note_kind: Literal[NoteKind.MACHINE]
    human_note_path: str
    human_note_title: str | None = None
    human_note_type: str | None = None
    canonical_title: str
    aliases: list[str] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list)
    topic_maps: list[str] = Field(default_factory=list)
    related_notes: list[str] = Field(default_factory=list)
    source_notes: list[str] = Field(default_factory=list)
    updated: str | None = None
    version: str | None = None

    @field_validator(
        "aliases", "topics", "topic_maps", "related_notes", "source_notes", mode="before"
    )
    @classmethod
    def default_lists(cls, value: Any) -> list[str]:
        if value in (None, ""):
            return []
        return value


class ReasoningFrontmatter(BaseFrontmatter):
    note_kind: Literal[NoteKind.REASONING_KNOWLEDGE]
    reasoning_type: ReasoningType
    question: str | None = None
    status: str | None = None
    source_notes: list[str] = Field(default_factory=list)
    promoted_to: list[str] = Field(default_factory=list)

    @field_validator("source_notes", "promoted_to", mode="before")
    @classmethod
    def default_reasoning_lists(cls, value: Any) -> list[str]:
        if value in (None, ""):
            return []
        return value


FrontmatterModel = (
    ReadingFrontmatter | BasicKnowledgeFrontmatter | MachineFrontmatter | ReasoningFrontmatter
)


class ParsedNote(BaseModel):
    frontmatter: FrontmatterModel
    body: str
    sections: dict[str, str] = Field(default_factory=dict)


class PatchCandidate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    op: PatchOperation
    target_note: str
    target_section: str | None = None
    content: str | None = None
    reason: str
    related_links: list[str] = Field(default_factory=list)
    expected_hash: str | None = None
    conflict_policy: PatchConflictPolicy = PatchConflictPolicy.MANUAL
    note_kind: NoteKind | None = None
    template_name: str | None = None

    @field_validator("related_links", mode="before")
    @classmethod
    def default_related_links(cls, value: Any) -> list[str]:
        if value in (None, ""):
            return []
        return value

    @model_validator(mode="after")
    def validate_by_operation(self) -> "PatchCandidate":
        section_required = {
            PatchOperation.APPEND_SECTION,
            PatchOperation.REPLACE_SECTION,
            PatchOperation.DELETE_SECTION,
        }
        content_required = {
            PatchOperation.CREATE_NOTE,
            PatchOperation.REPLACE_NOTE,
            PatchOperation.APPEND_SECTION,
            PatchOperation.REPLACE_SECTION,
        }

        if self.op in section_required and not self.target_section:
            raise ValueError("target_section is required for this patch operation")

        if self.op in content_required and not self.content:
            raise ValueError("content is required for this patch operation")

        if self.op == PatchOperation.DELETE_SECTION and self.content not in (None, ""):
            raise ValueError("delete_section does not accept content")

        return self


class PatchPreview(BaseModel):
    patch: PatchCandidate
    resolved_path: str
    before_text: str | None = None
    after_text: str | None = None
    conflict: bool = False
    conflict_reason: PatchConflictError | None = None
    missing_note_links: list[dict[str, str | None]] = Field(default_factory=list)
    missing_section_links: list[dict[str, str | None]] = Field(default_factory=list)
