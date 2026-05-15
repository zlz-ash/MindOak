from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


APP_LOGGER_NAME = "ash_backend"
DEFAULT_LOG_PATH = Path("D:/ash/backend/test-work/logs/app.log")


def configure_logging(log_path: Path = DEFAULT_LOG_PATH) -> logging.Logger:
    logger = logging.getLogger(APP_LOGGER_NAME)
    if logger.handlers:
        return logger

    log_path.parent.mkdir(parents=True, exist_ok=True)
    logger.setLevel(logging.INFO)
    logger.propagate = False

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    file_handler = RotatingFileHandler(
        log_path,
        maxBytes=1_048_576,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    logger.info("logging configured")
    return logger


def get_logger(name: str) -> logging.Logger:
    root_logger = logging.getLogger(APP_LOGGER_NAME)
    if not root_logger.handlers:
        configure_logging()
    return root_logger.getChild(name)
