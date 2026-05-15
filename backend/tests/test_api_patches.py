from __future__ import annotations

import asyncio
import unittest

from app.api.patches import PatchPreviewRequest, preview_patch_endpoint
from app.main import app


class PatchesApiTests(unittest.TestCase):
    def test_patch_preview_endpoint_returns_preview(self) -> None:
        response = asyncio.run(
            preview_patch_endpoint(
                PatchPreviewRequest(
                    vault_root="D:/ash/backend/test-fixtures/vault",
                    patch={
                        "op": "replace_section",
                        "target_note": "Knowledge/Basic/Cognitive Load.md",
                        "target_section": "Explanation",
                        "content": "Updated through API.",
                        "reason": "preview patch",
                    },
                )
            )
        )

        payload = response.model_dump(mode="json")
        self.assertFalse(payload["conflict"])
        self.assertIn("Updated through API.", payload["after_text"])

    def test_patches_router_is_registered(self) -> None:
        paths = {route.path for route in app.routes}
        self.assertIn("/patches/preview", paths)


if __name__ == "__main__":
    unittest.main()
