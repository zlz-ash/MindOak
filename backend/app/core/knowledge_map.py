from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field

from app.core.review_scope import ReviewScope, ReviewScopeResolver
from app.core.retrieval import RetrievedMachineNote
from app.core.vault_knowledge_loader import VaultKnowledgeLoader


class ScopedKnowledgeMap(BaseModel):
    scope: ReviewScope
    notes: list[RetrievedMachineNote] = Field(default_factory=list)


class KnowledgeMapBuilder:
    def __init__(
        self,
        loader: VaultKnowledgeLoader | None = None,
        resolver: ReviewScopeResolver | None = None,
    ) -> None:
        self.loader = loader or VaultKnowledgeLoader()
        self.resolver = resolver or ReviewScopeResolver()

    def build(self, vault_root: Path, scope: ReviewScope) -> ScopedKnowledgeMap:
        all_notes = self.loader.load_basic_notes(vault_root)
        scoped_notes = self.resolver.filter_notes(all_notes, scope)
        return ScopedKnowledgeMap(scope=scope, notes=scoped_notes)
