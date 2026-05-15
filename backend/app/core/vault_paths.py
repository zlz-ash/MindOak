from __future__ import annotations

from pathlib import Path


class VaultPathError(ValueError):
    pass


class VaultPaths:
    def __init__(self, vault_root: Path) -> None:
        self.vault_root = vault_root.expanduser().resolve()

    def resolve_note_path(self, note_path: str | Path) -> Path:
        normalized = self._normalize_input_path(note_path)
        if normalized.is_absolute():
            candidate = normalized.resolve()
        else:
            candidate = (self.vault_root / normalized).resolve()

        self._ensure_inside_vault(candidate)
        return candidate

    def _normalize_input_path(self, note_path: str | Path) -> Path:
        text = str(note_path).strip()
        if not text:
            raise VaultPathError("note path cannot be empty")

        return Path(text.replace("\\", "/"))

    def _ensure_inside_vault(self, candidate: Path) -> None:
        try:
            candidate.relative_to(self.vault_root)
        except ValueError as exc:
            raise VaultPathError("resolved path escapes the configured vault root") from exc

