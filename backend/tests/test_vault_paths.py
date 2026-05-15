from __future__ import annotations

import unittest
from pathlib import Path

from app.core.vault_paths import VaultPathError, VaultPaths


class VaultPathsTests(unittest.TestCase):
    def test_resolve_note_path_keeps_target_inside_vault(self) -> None:
        vault_root = Path("D:/ash/backend/test-fixtures/vault")
        vault = VaultPaths(vault_root)
        resolved = vault.resolve_note_path("Knowledge/Basic/Cognitive Load.md")
        self.assertEqual(
            resolved,
            vault_root.resolve() / "Knowledge" / "Basic" / "Cognitive Load.md",
        )

    def test_resolve_note_path_rejects_escape_outside_vault(self) -> None:
        vault = VaultPaths(Path("D:/ash/backend/test-fixtures/vault"))
        with self.assertRaises(VaultPathError):
            vault.resolve_note_path("../outside.md")

    def test_resolve_note_path_rejects_absolute_path_outside_vault(self) -> None:
        vault = VaultPaths(Path("D:/ash/backend/test-fixtures/vault"))
        with self.assertRaises(VaultPathError):
            vault.resolve_note_path("D:\\other\\vault\\note.md")

    def test_resolve_note_path_normalizes_mixed_separators(self) -> None:
        vault_root = Path("D:/ash/backend/test-fixtures/vault")
        vault = VaultPaths(vault_root)
        resolved = vault.resolve_note_path("Knowledge\\Basic/Attention.md")
        self.assertEqual(
            resolved,
            vault_root.resolve() / "Knowledge" / "Basic" / "Attention.md",
        )


if __name__ == "__main__":
    unittest.main()
