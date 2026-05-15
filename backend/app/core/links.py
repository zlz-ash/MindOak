from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, Field

from app.core.template_parser import extract_sections
from app.core.vault_paths import VaultPathError, VaultPaths


@dataclass(eq=True, frozen=True)
class ObsidianLink:
    raw: str
    note: str
    section: str | None = None
    alias: str | None = None


class LinkValidationResult(BaseModel):
    missing_note_links: list[ObsidianLink] = Field(default_factory=list)
    missing_section_links: list[ObsidianLink] = Field(default_factory=list)


class BacklinkMatch(BaseModel):
    source_note: str
    link: ObsidianLink


WIKI_LINK_PATTERN = re.compile(r"\[\[([^\]]+)\]\]")


def extract_obsidian_links(markdown_text: str) -> list[ObsidianLink]:
    links: list[ObsidianLink] = []
    for match in WIKI_LINK_PATTERN.finditer(markdown_text):
        raw = match.group(0)
        content = match.group(1)
        note_and_section, _, alias = content.partition("|")
        note, _, section = note_and_section.partition("#")
        links.append(
            ObsidianLink(
                raw=raw,
                note=note.strip(),
                section=section.strip() or None,
                alias=alias.strip() or None,
            )
        )
    return links


class LinkValidator:
    def __init__(self, vault_paths: VaultPaths) -> None:
        self.vault_paths = vault_paths

    def validate_markdown_links(self, markdown_text: str) -> LinkValidationResult:
        result = LinkValidationResult()
        for link in extract_obsidian_links(markdown_text):
            note_path = self._find_note_path(link.note)
            if note_path is None:
                result.missing_note_links.append(link)
                continue
            if link.section:
                sections = extract_sections(note_path.read_text(encoding="utf-8"))
                if link.section not in sections:
                    result.missing_section_links.append(link)
        return result

    def find_backlinks_for_note(self, note_name: str) -> list[BacklinkMatch]:
        matches: list[BacklinkMatch] = []
        for markdown_file in self._iter_markdown_files():
            text = markdown_file.read_text(encoding="utf-8")
            for link in extract_obsidian_links(text):
                if link.note == note_name:
                    matches.append(
                        BacklinkMatch(
                            source_note=self._relative_path(markdown_file),
                            link=link,
                        )
                    )
        return matches

    def find_backlinks_for_section(self, note_name: str, section_name: str) -> list[BacklinkMatch]:
        return [
            match
            for match in self.find_backlinks_for_note(note_name)
            if match.link.section == section_name
        ]

    def _find_note_path(self, note_name: str) -> Path | None:
        candidates = list(self.vault_paths.vault_root.rglob(f"{note_name}.md"))
        return candidates[0] if candidates else None

    def _iter_markdown_files(self) -> list[Path]:
        return list(self.vault_paths.vault_root.rglob("*.md"))

    def _relative_path(self, path: Path) -> str:
        try:
            return str(path.resolve().relative_to(self.vault_paths.vault_root)).replace("\\", "/")
        except (ValueError, VaultPathError):
            return str(path)

