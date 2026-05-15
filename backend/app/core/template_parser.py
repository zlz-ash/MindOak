from __future__ import annotations

from collections.abc import Iterable

import yaml
from pydantic import ValidationError

from app.core.models import (
    BasicKnowledgeFrontmatter,
    FrontmatterModel,
    MachineFrontmatter,
    NoteKind,
    ParsedNote,
    ReadingFrontmatter,
    ReasoningFrontmatter,
)


class TemplateParseError(ValueError):
    pass


def parse_note(markdown_text: str) -> ParsedNote:
    frontmatter_data, body = _split_frontmatter(markdown_text)
    frontmatter = _build_frontmatter_model(frontmatter_data)
    sections = extract_sections(body)
    return ParsedNote(frontmatter=frontmatter, body=body, sections=sections)


def extract_sections(markdown_body: str) -> dict[str, str]:
    sections: dict[str, str] = {}
    current_heading: str | None = None
    current_lines: list[str] = []

    for line in markdown_body.splitlines():
        if line.startswith("## "):
            if current_heading is not None:
                sections[current_heading] = "\n".join(current_lines).strip()
            current_heading = line[3:].strip()
            current_lines = []
            continue

        if current_heading is not None:
            current_lines.append(line)

    if current_heading is not None:
        sections[current_heading] = "\n".join(current_lines).strip()

    return sections


def missing_sections(parsed_note: ParsedNote, expected_sections: Iterable[str]) -> list[str]:
    return [section for section in expected_sections if section not in parsed_note.sections]


def empty_sections(parsed_note: ParsedNote) -> list[str]:
    return [name for name, content in parsed_note.sections.items() if not content.strip()]


def _split_frontmatter(markdown_text: str) -> tuple[dict, str]:
    lines = markdown_text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise TemplateParseError("markdown note is missing YAML frontmatter")

    end_index = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end_index = index
            break

    if end_index is None:
        raise TemplateParseError("markdown note frontmatter is not closed")

    frontmatter_text = "\n".join(lines[1:end_index])
    body = "\n".join(lines[end_index + 1 :]).lstrip("\n")

    raw_data = yaml.safe_load(frontmatter_text) or {}
    if not isinstance(raw_data, dict):
        raise TemplateParseError("frontmatter must parse into a mapping")

    return raw_data, body


def _build_frontmatter_model(data: dict) -> FrontmatterModel:
    note_kind = data.get("note_kind")
    model_map = {
        NoteKind.READING.value: ReadingFrontmatter,
        NoteKind.BASIC_KNOWLEDGE.value: BasicKnowledgeFrontmatter,
        NoteKind.MACHINE.value: MachineFrontmatter,
        NoteKind.REASONING_KNOWLEDGE.value: ReasoningFrontmatter,
    }
    model_cls = model_map.get(note_kind)
    if model_cls is None:
        raise TemplateParseError(f"unsupported note_kind: {note_kind!r}")

    try:
        return model_cls.model_validate(data)
    except ValidationError as exc:
        raise TemplateParseError(str(exc)) from exc

