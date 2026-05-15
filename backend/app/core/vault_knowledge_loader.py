from __future__ import annotations

from pathlib import Path

from app.core.retrieval import RetrievedMachineNote
from app.core.template_parser import TemplateParseError, parse_note


class VaultKnowledgeLoader:
    def load_basic_notes(self, vault_root: Path) -> list[RetrievedMachineNote]:
        roots = [
            vault_root / "Knowledge" / "Basic",
            vault_root / "Knowledge" / "Tech",
        ]

        notes: list[RetrievedMachineNote] = []
        for knowledge_root in roots:
            if not knowledge_root.exists():
                continue

            for note_path in sorted(knowledge_root.rglob("*.md")):
                try:
                    parsed = parse_note(note_path.read_text(encoding="utf-8"))
                except (OSError, TemplateParseError):
                    continue

                title = getattr(parsed.frontmatter, "title", None) or note_path.stem
                summary = (
                    parsed.sections.get("One-sentence Claim")
                    or parsed.sections.get("Summary")
                    or parsed.sections.get("是什么")
                    or parsed.sections.get("Explanation")
                    or ""
                )
                notes.append(
                    RetrievedMachineNote(
                        canonical_title=title,
                        summary=summary,
                        human_note_path=note_path.relative_to(vault_root).as_posix(),
                        topic_maps=getattr(parsed.frontmatter, "related_maps", []),
                        section_index=list(parsed.sections.keys()),
                        related_notes=getattr(parsed.frontmatter, "related_notes", []),
                        source_notes=getattr(parsed.frontmatter, "source_notes", []),
                    )
                )
        return notes
