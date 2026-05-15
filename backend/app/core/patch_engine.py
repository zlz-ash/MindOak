from __future__ import annotations

import hashlib
from pathlib import Path

from app.core.logging_config import get_logger
from app.core.models import (
    PatchCandidate,
    PatchConflictError,
    PatchOperation,
    PatchPreview,
)
from app.core.links import LinkValidator
from app.core.vault_paths import VaultPaths
from app.core.vault_writer import VaultWriter


class PatchPreviewer:
    def __init__(self, vault_paths: VaultPaths) -> None:
        self.vault_paths = vault_paths
        self.link_validator = LinkValidator(vault_paths)
        self.logger = get_logger("core.patch_previewer")

    def preview(self, patch: PatchCandidate) -> PatchPreview:
        resolved_path = self.vault_paths.resolve_note_path(patch.target_note)
        self.logger.info(
            "preview start | op=%s | target_note=%s | resolved_path=%s",
            patch.op,
            patch.target_note,
            resolved_path,
        )

        if patch.op == PatchOperation.CREATE_NOTE:
            if resolved_path.exists():
                self.logger.warning("preview conflict | note already exists | target_note=%s", patch.target_note)
                return PatchPreview(
                    patch=patch,
                    resolved_path=str(resolved_path),
                    conflict=True,
                    conflict_reason=PatchConflictError.TARGET_NOTE_EXISTS,
                )
            return PatchPreview(
                patch=patch,
                resolved_path=str(resolved_path),
                before_text=None,
                after_text=patch.content,
            )

        if patch.op == PatchOperation.REPLACE_NOTE:
            if not resolved_path.exists():
                self.logger.warning("preview conflict | note missing | target_note=%s", patch.target_note)
                return PatchPreview(
                    patch=patch,
                    resolved_path=str(resolved_path),
                    conflict=True,
                    conflict_reason=PatchConflictError.TARGET_NOTE_MISSING,
                )
            before_text = resolved_path.read_text(encoding="utf-8")
            if patch.expected_hash:
                current_hash = hashlib.sha256(before_text.encode("utf-8")).hexdigest()
                if current_hash != patch.expected_hash:
                    self.logger.warning(
                        "preview conflict | expected hash mismatch | target_note=%s",
                        patch.target_note,
                    )
                    return PatchPreview(
                        patch=patch,
                        resolved_path=str(resolved_path),
                        before_text=before_text,
                        conflict=True,
                        conflict_reason=PatchConflictError.EXPECTED_HASH_MISMATCH,
                    )
            after_text = patch.content
            preview = PatchPreview(
                patch=patch,
                resolved_path=str(resolved_path),
                before_text=before_text,
                after_text=after_text,
                missing_note_links=[
                    {
                        "raw": link.raw,
                        "note": link.note,
                        "section": link.section,
                        "alias": link.alias,
                    }
                    for link in self.link_validator.validate_markdown_links(after_text).missing_note_links
                ],
                missing_section_links=[
                    {
                        "raw": link.raw,
                        "note": link.note,
                        "section": link.section,
                        "alias": link.alias,
                    }
                    for link in self.link_validator.validate_markdown_links(after_text).missing_section_links
                ],
            )
            self.logger.info(
                "preview completed | target_note=%s | missing_note_links=%s | missing_section_links=%s",
                patch.target_note,
                len(preview.missing_note_links),
                len(preview.missing_section_links),
            )
            return preview

        if not resolved_path.exists():
            self.logger.warning("preview conflict | note missing | target_note=%s", patch.target_note)
            return PatchPreview(
                patch=patch,
                resolved_path=str(resolved_path),
                conflict=True,
                conflict_reason=PatchConflictError.TARGET_NOTE_MISSING,
            )

        before_text = resolved_path.read_text(encoding="utf-8")
        section_body, after_text = self._apply_preview(before_text, patch)
        if after_text is None:
            self.logger.warning(
                "preview conflict | section missing | target_note=%s | target_section=%s",
                patch.target_note,
                patch.target_section,
            )
            return PatchPreview(
                patch=patch,
                resolved_path=str(resolved_path),
                before_text=before_text,
                conflict=True,
                conflict_reason=PatchConflictError.TARGET_SECTION_MISSING,
            )
        if patch.expected_hash and section_body is not None:
            current_hash = hashlib.sha256(section_body.encode("utf-8")).hexdigest()
            if current_hash != patch.expected_hash:
                self.logger.warning(
                    "preview conflict | expected hash mismatch | target_note=%s | target_section=%s",
                    patch.target_note,
                    patch.target_section,
                )
                return PatchPreview(
                    patch=patch,
                    resolved_path=str(resolved_path),
                    before_text=before_text,
                    conflict=True,
                    conflict_reason=PatchConflictError.EXPECTED_HASH_MISMATCH,
                )
        preview = PatchPreview(
            patch=patch,
            resolved_path=str(resolved_path),
            before_text=before_text,
            after_text=after_text,
            missing_note_links=[
                {
                    "raw": link.raw,
                    "note": link.note,
                    "section": link.section,
                    "alias": link.alias,
                }
                for link in self.link_validator.validate_markdown_links(after_text).missing_note_links
            ],
            missing_section_links=[
                {
                    "raw": link.raw,
                    "note": link.note,
                    "section": link.section,
                    "alias": link.alias,
                }
                for link in self.link_validator.validate_markdown_links(after_text).missing_section_links
            ],
        )
        self.logger.info(
            "preview completed | target_note=%s | missing_note_links=%s | missing_section_links=%s",
            patch.target_note,
            len(preview.missing_note_links),
            len(preview.missing_section_links),
        )
        return preview

    def _apply_preview(self, before_text: str, patch: PatchCandidate) -> tuple[str | None, str | None]:
        assert patch.target_section is not None

        lines = before_text.splitlines()
        target_heading = f"## {patch.target_section}"
        start_index = None
        end_index = len(lines)

        for index, line in enumerate(lines):
            if line.strip() == target_heading:
                start_index = index
                for next_index in range(index + 1, len(lines)):
                    if lines[next_index].startswith("## "):
                        end_index = next_index
                        break
                break

        if start_index is None:
            return None, None

        existing_body = lines[start_index + 1 : end_index]
        trimmed_existing = self._trim_edge_blank_lines(existing_body)
        current_section_body = "\n".join(trimmed_existing)

        if patch.op == PatchOperation.DELETE_SECTION:
            new_lines = lines[:start_index]
            if start_index > 0 and start_index < len(lines) and new_lines and new_lines[-1] == "":
                while new_lines and new_lines[-1] == "":
                    new_lines.pop()
                new_lines.append("")
            new_lines.extend(lines[end_index:])
            return current_section_body, self._join_lines(new_lines)

        replacement_lines = [target_heading, ""]
        if patch.content:
            replacement_lines.extend(patch.content.splitlines())

        if patch.op == PatchOperation.APPEND_SECTION:
            replacement_lines = [target_heading, ""]
            replacement_lines.extend(trimmed_existing)
            if trimmed_existing:
                replacement_lines.append("")
            replacement_lines.extend(patch.content.splitlines())

        new_lines = lines[:start_index] + replacement_lines + lines[end_index:]
        return current_section_body, self._join_lines(new_lines)

    def _trim_edge_blank_lines(self, lines: list[str]) -> list[str]:
        start = 0
        end = len(lines)

        while start < end and not lines[start].strip():
            start += 1
        while end > start and not lines[end - 1].strip():
            end -= 1

        return lines[start:end]

    def _join_lines(self, lines: list[str]) -> str:
        text = "\n".join(lines).rstrip()
        return f"{text}\n"


class PatchApplier:
    def __init__(self, vault_writer: VaultWriter | None = None) -> None:
        self.vault_writer = vault_writer or VaultWriter()
        self.logger = get_logger("core.patch_applier")

    def apply(self, preview: PatchPreview) -> Path:
        if preview.conflict:
            raise ValueError("cannot apply a conflicted patch preview")

        if preview.after_text is None:
            raise ValueError("patch preview has no output to apply")

        resolved_path = Path(preview.resolved_path)
        written_path = self.vault_writer.write_text(resolved_path, preview.after_text)
        self.logger.info("patch written | resolved_path=%s", written_path)
        return written_path
