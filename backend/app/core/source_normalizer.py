from __future__ import annotations

from app.core.source_models import NormalizedSource, SourceInput


class SourceNormalizer:
    def normalize(self, source_input: SourceInput) -> NormalizedSource:
        normalized_text = self._normalize_text(source_input.text)
        return NormalizedSource(
            kind=source_input.kind,
            title=source_input.title.strip(),
            normalized_text=normalized_text,
            url=source_input.url,
            source_author=source_input.source_author,
        )

    def to_raw_source_note(self, normalized: NormalizedSource) -> str:
        url_line = normalized.url or ""
        author_line = normalized.source_author or ""
        return (
            "---\n"
            "note_kind: source\n"
            f"title: {normalized.title}\n"
            f"source_kind: {normalized.kind.value}\n"
            f"source_url: {url_line}\n"
            f"source_author: {author_line}\n"
            "---\n"
            f"# {normalized.title}\n\n"
            "## Content\n\n"
            f"{normalized.normalized_text}\n"
        )

    def _normalize_text(self, text: str) -> str:
        lines = [line.strip() for line in text.strip().splitlines()]
        return "\n".join(lines).strip()

