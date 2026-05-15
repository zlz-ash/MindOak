from __future__ import annotations

import unittest
from pathlib import Path
from uuid import uuid4

from app.core.runtime_settings import RuntimeSettingsStore


class RuntimeSettingsStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.work_root = Path(f"D:/ash/backend/test-work/runtime-settings-{uuid4().hex}")
        self.work_root.mkdir(parents=True, exist_ok=True)
        self.settings_path = self.work_root / "runtime-settings.json"
        self.default_vault_root = self.work_root / "default-vault"
        self.default_vault_root.mkdir(parents=True, exist_ok=True)
        self.store = RuntimeSettingsStore(self.settings_path, self.default_vault_root)

    def test_load_returns_default_when_settings_file_is_missing(self) -> None:
        settings = self.store.load()

        self.assertEqual(settings.vault_root, str(self.default_vault_root.resolve()))

    def test_save_vault_root_persists_normalized_directory(self) -> None:
        custom_vault_root = self.work_root / "my-vault"
        custom_vault_root.mkdir(parents=True, exist_ok=True)

        saved = self.store.save_vault_root(str(custom_vault_root))
        loaded = self.store.load()

        self.assertEqual(saved.vault_root, str(custom_vault_root.resolve()))
        self.assertEqual(loaded.vault_root, str(custom_vault_root.resolve()))

    def test_save_vault_root_rejects_missing_directory(self) -> None:
        missing_vault_root = self.work_root / "missing-vault"

        with self.assertRaises(ValueError):
            self.store.save_vault_root(str(missing_vault_root))


if __name__ == "__main__":
    unittest.main()
