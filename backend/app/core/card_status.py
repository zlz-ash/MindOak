from __future__ import annotations

from app.core.models import BasicKnowledgeFrontmatter


class CardStatusUpdater:
    def mark_basic_note_changed(
        self, frontmatter: BasicKnowledgeFrontmatter
    ) -> BasicKnowledgeFrontmatter:
        if frontmatter.card_status in {"candidate", "generated", "needs_review"}:
            return frontmatter.model_copy(update={"card_status": "needs_review"})
        return frontmatter

