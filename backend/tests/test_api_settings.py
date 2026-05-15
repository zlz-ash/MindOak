from __future__ import annotations

import asyncio
import unittest
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException

from app.api import settings as settings_api
from app.api.settings import UpdateVaultRootRequest, get_vault_root_endpoint, update_vault_root_endpoint
from app.core.runtime_settings import RuntimeSettingsStore
from app.main import app


class SettingsApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.original_store = settings_api.store
        self.work_root = Path(f"D:/ash/backend/test-work/settings-api-{uuid4().hex}")
        self.work_root.mkdir(parents=True, exist_ok=True)
        self.default_vault_root = self.work_root / "default-vault"
        self.default_vault_root.mkdir(parents=True, exist_ok=True)
        settings_api.store = RuntimeSettingsStore(
            self.work_root / "runtime-settings.json",
            self.default_vault_root,
        )

    def tearDown(self) -> None:
        settings_api.store = self.original_store

    def test_get_vault_root_endpoint_returns_current_setting(self) -> None:
        response = asyncio.run(get_vault_root_endpoint())

        self.assertEqual(response.vault_root, str(self.default_vault_root.resolve()))

    def test_update_vault_root_endpoint_persists_path(self) -> None:
        new_vault_root = self.work_root / "obsidian-vault"
        new_vault_root.mkdir(parents=True, exist_ok=True)

        response = asyncio.run(
            update_vault_root_endpoint(UpdateVaultRootRequest(vault_root=str(new_vault_root)))
        )

        self.assertEqual(response.vault_root, str(new_vault_root.resolve()))

    def test_update_vault_root_endpoint_rejects_missing_path(self) -> None:
        with self.assertRaises(HTTPException) as context:
            asyncio.run(
                update_vault_root_endpoint(
                    UpdateVaultRootRequest(vault_root=str(self.work_root / "missing-vault"))
                )
            )

        self.assertEqual(context.exception.status_code, 400)

    def test_settings_router_is_registered(self) -> None:
        paths = {route.path for route in app.routes}
        self.assertIn("/settings/vault-root", paths)

    def test_settings_endpoint_allows_frontend_origin_preflight(self) -> None:
        async def receive() -> dict:
            return {"type": "http.request", "body": b"", "more_body": False}

        sent_messages: list[dict] = []

        async def send(message: dict) -> None:
            sent_messages.append(message)

        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "OPTIONS",
            "scheme": "http",
            "path": "/settings/vault-root",
            "raw_path": b"/settings/vault-root",
            "query_string": b"",
            "headers": [
                (b"origin", b"http://127.0.0.1:4010"),
                (b"access-control-request-method", b"PUT"),
            ],
            "client": ("127.0.0.1", 50000),
            "server": ("127.0.0.1", 8010),
        }

        asyncio.run(app(scope, receive, send))

        start_message = next(message for message in sent_messages if message["type"] == "http.response.start")
        headers = {key.decode("latin-1"): value.decode("latin-1") for key, value in start_message["headers"]}

        self.assertEqual(start_message["status"], 200)
        self.assertEqual(
            headers.get("access-control-allow-origin"),
            "http://127.0.0.1:4010",
        )


if __name__ == "__main__":
    unittest.main()
