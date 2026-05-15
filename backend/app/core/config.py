from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, ConfigDict, field_validator


class VaultConfig(BaseModel):
    model_config = ConfigDict(extra="ignore")

    vault_root: Path

    @field_validator("vault_root")
    @classmethod
    def normalize_vault_root(cls, value: Path) -> Path:
        return value.expanduser().resolve()

