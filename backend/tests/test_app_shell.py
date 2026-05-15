from __future__ import annotations

import unittest

from app.main import app


class AppShellTests(unittest.TestCase):
    def test_api_routes_are_registered(self) -> None:
        paths = {route.path for route in app.routes}

        self.assertIn("/health", paths)
        self.assertIn("/notes/parse", paths)
        self.assertIn("/patches/preview", paths)
        self.assertIn("/patches/apply", paths)
        self.assertIn("/ingest/preview", paths)
        self.assertIn("/buffer/items", paths)
        self.assertIn("/vault-map/tree", paths)
        self.assertNotIn("/", paths)
        self.assertNotIn("/assets", paths)


if __name__ == "__main__":
    unittest.main()
