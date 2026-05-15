from __future__ import annotations

from pydantic import BaseModel, Field

from app.core.machine_notes import GeneratedMachineNote


class RetrievedMachineNote(BaseModel):
    canonical_title: str
    summary: str
    human_note_path: str | None = None
    topic_maps: list[str] = Field(default_factory=list)
    section_index: list[str] = Field(default_factory=list)
    related_notes: list[str] = Field(default_factory=list)
    source_notes: list[str] = Field(default_factory=list)


class RetrievalBundle(BaseModel):
    current_topic_map: str | None = None
    machine_notes: list[RetrievedMachineNote] = Field(default_factory=list)


class RetrievalBuilder:
    def build(
        self, current_topic_map: str | None, machine_notes: list[GeneratedMachineNote | RetrievedMachineNote]
    ) -> RetrievalBundle:
        return RetrievalBundle(
            current_topic_map=current_topic_map,
            machine_notes=[self._to_retrieved_machine_note(note) for note in machine_notes],
        )

    def _to_retrieved_machine_note(
        self, note: GeneratedMachineNote | RetrievedMachineNote
    ) -> RetrievedMachineNote:
        if isinstance(note, RetrievedMachineNote):
            return note
        section_index = self._extract_section_index(note.body)
        summary = self._extract_section(note.body, "Summary")
        return RetrievedMachineNote(
            canonical_title=note.frontmatter.canonical_title,
            summary=summary,
            human_note_path=note.frontmatter.human_note_path,
            topic_maps=note.frontmatter.topic_maps,
            section_index=section_index,
            related_notes=note.frontmatter.related_notes,
            source_notes=note.frontmatter.source_notes,
        )

    def _extract_section_index(self, body: str) -> list[str]:
        section_text = self._extract_section(body, "Section Index")
        lines = [line.strip() for line in section_text.splitlines() if line.strip()]
        return [line.removeprefix("- ").strip() for line in lines]

    def _extract_section(self, body: str, target: str) -> str:
        lines = body.splitlines()
        heading = f"## {target}"
        start = None
        end = len(lines)
        for index, line in enumerate(lines):
            if line.strip() == heading:
                start = index + 1
                for next_index in range(start, len(lines)):
                    if lines[next_index].startswith("## "):
                        end = next_index
                        break
                break
        if start is None:
            return ""
        return "\n".join(lines[start:end]).strip()
