from __future__ import annotations

from pydantic import BaseModel

from app.core.models import MachineFrontmatter, ParsedNote


class GeneratedMachineNote(BaseModel):
    frontmatter: MachineFrontmatter
    body: str


class MachineNoteGenerator:
    def generate(self, parsed_note: ParsedNote, human_note_path: str) -> GeneratedMachineNote:
        frontmatter = parsed_note.frontmatter
        title = getattr(frontmatter, "title", None) or "Untitled Note"
        topics = getattr(frontmatter, "topics", [])
        related_maps = getattr(frontmatter, "related_maps", [])
        related_notes = getattr(frontmatter, "related_notes", [])
        source_notes = getattr(frontmatter, "source_notes", [])

        machine_frontmatter = MachineFrontmatter(
            note_kind="machine",
            human_note_path=human_note_path,
            human_note_title=title,
            human_note_type=getattr(frontmatter, "note_kind", None),
            canonical_title=title,
            topics=topics,
            topic_maps=related_maps,
            related_notes=related_notes,
            source_notes=source_notes,
            version="v0.1",
        )

        summary = self._select_summary(parsed_note)
        section_index = list(parsed_note.sections.keys())
        body = self._render_body(
            canonical_title=title,
            summary=summary,
            topic_maps=related_maps,
            section_index=section_index,
            related_notes=related_notes,
            source_notes=source_notes,
        )
        return GeneratedMachineNote(frontmatter=machine_frontmatter, body=body)

    def _select_summary(self, parsed_note: ParsedNote) -> str:
        for key in ("One-sentence Claim", "Summary", "Short Answer", "Explanation"):
            if key in parsed_note.sections and parsed_note.sections[key].strip():
                return parsed_note.sections[key].strip()
        return ""

    def _render_body(
        self,
        canonical_title: str,
        summary: str,
        topic_maps: list[str],
        section_index: list[str],
        related_notes: list[str],
        source_notes: list[str],
    ) -> str:
        topic_lines = topic_maps or []
        section_lines = [f"- {section}" for section in section_index]
        related_lines = related_notes or []
        source_lines = source_notes or []

        parts = [
            f"# {canonical_title}",
            "",
            "## Summary",
            "",
            summary,
            "",
            "## Topic Placement",
            "",
            *topic_lines,
            "",
            "## Section Index",
            "",
            *section_lines,
            "",
            "## Related Links",
            "",
            *related_lines,
            "",
            "## Source Links",
            "",
            *source_lines,
            "",
            "## Update Hints",
            "",
            "Review the section index before choosing a patch target.",
            "",
        ]
        return "\n".join(parts)

