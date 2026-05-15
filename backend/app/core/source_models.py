from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class SourceKind(StrEnum):
    TEXT = "text"
    WEB = "web"


class SourceInput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    kind: SourceKind
    title: str = ""
    text: str
    url: str | None = None
    source_author: str | None = None


class NormalizedSource(BaseModel):
    model_config = ConfigDict(extra="ignore")

    kind: SourceKind
    title: str
    normalized_text: str
    url: str | None = None
    source_author: str | None = None
