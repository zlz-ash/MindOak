from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel

from app.core.config import VaultConfig


DEFAULT_VAULT_ROOT = Path("D:/ash/backend/test-work/live-vault")
DEFAULT_SETTINGS_PATH = Path("D:/ash/backend/test-work/runtime-settings.json")


class RuntimeSettings(BaseModel):
    vault_root: str


class RuntimeSettingsStore:
    def __init__(self, settings_path: Path, default_vault_root: Path = DEFAULT_VAULT_ROOT) -> None:
        self.settings_path = settings_path
        self.default_vault_root = default_vault_root

    def load(self) -> RuntimeSettings:
        if not self.settings_path.exists():
            return RuntimeSettings(vault_root=str(self.default_vault_root))

        payload = json.loads(self.settings_path.read_text(encoding="utf-8"))
        vault_root = payload.get("vault_root", str(self.default_vault_root))
        normalized = self._normalize_existing_directory(vault_root)
        return RuntimeSettings(vault_root=str(normalized))

    def save_vault_root(self, vault_root: str) -> RuntimeSettings:
        normalized = self._normalize_existing_directory(vault_root)
        settings = RuntimeSettings(vault_root=str(normalized))
        self.settings_path.parent.mkdir(parents=True, exist_ok=True)
        self.settings_path.write_text(settings.model_dump_json(indent=2), encoding="utf-8")
        return settings

    def _normalize_existing_directory(self, vault_root: str) -> Path:
        normalized = VaultConfig(vault_root=Path(vault_root)).vault_root
        if not normalized.exists():
            raise ValueError(f"Vault root does not exist: {normalized}")
        if not normalized.is_dir():
            raise ValueError(f"Vault root must be a directory: {normalized}")
        return normalized
