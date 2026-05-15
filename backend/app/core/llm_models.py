from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.core.models import PatchCandidate


class ExtractionResult(BaseModel):
    model_config = ConfigDict(extra="ignore")

    generated_title: str = ""
    knowledge_family: str = ""
    summary: str
    basic_knowledge_points: list[str] = Field(default_factory=list)
    reasoning_points: list[str] = Field(default_factory=list)
    what_it_is: str = ""
    why_it_matters: str = ""
    how_to_use: list[str] = Field(default_factory=list)
    related_notes: list[str] = Field(default_factory=list)
    relationship_notes: list[str] = Field(default_factory=list)
    merge_strategy: str = "create_note"
    best_target_note: str = ""


class PatchSuggestionResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    patches: list[PatchCandidate] = Field(default_factory=list)
