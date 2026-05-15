from __future__ import annotations

import logging
import unittest
from pathlib import Path
from uuid import uuid4

from app.core.logging_config import APP_LOGGER_NAME, configure_logging, get_logger


class LoggingConfigTests(unittest.TestCase):
    def setUp(self) -> None:
        self.log_path = Path(f"D:/ash/backend/test-work/logs-{uuid4().hex}/app.log")
        self.logger = logging.getLogger(APP_LOGGER_NAME)
        for handler in list(self.logger.handlers):
            self.logger.removeHandler(handler)
            handler.close()
        self.logger.setLevel(logging.NOTSET)
        self.logger.propagate = True

    def test_configure_logging_creates_log_file_and_handlers(self) -> None:
        logger = configure_logging(self.log_path)
        logger.info("hello logging")

        self.assertTrue(self.log_path.exists())
        contents = self.log_path.read_text(encoding="utf-8")
        self.assertIn("hello logging", contents)
        self.assertGreaterEqual(len(logger.handlers), 2)

    def test_get_logger_returns_child_logger(self) -> None:
        configure_logging(self.log_path)

        child_logger = get_logger("api.patches")
        child_logger.warning("child logger line")

        self.assertEqual(child_logger.name, f"{APP_LOGGER_NAME}.api.patches")
        contents = self.log_path.read_text(encoding="utf-8")
        self.assertIn("child logger line", contents)

    def test_configure_logging_is_idempotent(self) -> None:
        first_logger = configure_logging(self.log_path)
        handler_count = len(first_logger.handlers)

        second_logger = configure_logging(self.log_path)

        self.assertIs(first_logger, second_logger)
        self.assertEqual(len(second_logger.handlers), handler_count)


if __name__ == "__main__":
    unittest.main()
