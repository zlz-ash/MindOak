from __future__ import annotations

import asyncio
import shutil
import unittest
import uuid
from pathlib import Path

from app.api.patches import ApplyPatchRequest, apply_patch_endpoint
from app.main import app


class ApplyPatchApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture_root = Path("D:/ash/backend/test-fixtures/vault")
        self.work_root = Path(f"D:/ash/backend/test-work/{uuid.uuid4().hex}/vault")
        shutil.copytree(self.fixture_root, self.work_root)

    def test_apply_patch_endpoint_writes_and_returns_post_apply_data(self) -> None:
        response = asyncio.run(
            apply_patch_endpoint(
                ApplyPatchRequest(
                    vault_root=str(self.work_root),
                    patch={
                        "op": "replace_section",
                        "target_note": "Knowledge/Basic/Cognitive Load.md",
                        "target_section": "Explanation",
                        "content": "Updated through apply endpoint.",
                        "reason": "apply patch",
                    },
                )
            )
        )

        payload = response.model_dump(mode="json")
        self.assertTrue(payload["applied"])
        self.assertIn("Updated through apply endpoint.", payload["written_text"])
        self.assertIsNotNone(payload["generated_machine_note"])
        self.assertTrue(payload["impacted_backlinks"])

    def test_apply_router_is_registered(self) -> None:
        paths = {route.path for route in app.routes}
        self.assertIn("/patches/apply", paths)


if __name__ == "__main__":
    unittest.main()
