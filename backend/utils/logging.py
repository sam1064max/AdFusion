"""Structured logging with coloured console output and optional JSON file sink.

Usage::

    from backend.utils.logging import get_logger

    logger = get_logger(__name__)
    logger.info("pipeline started", stage="slm_filter", request_id="abc-123")
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# ── Colour palette for console output ───────────────────────────────────
_COLORS: dict[int, str] = {
    logging.DEBUG: "\033[36m",     # cyan
    logging.INFO: "\033[32m",      # green
    logging.WARNING: "\033[33m",   # yellow
    logging.ERROR: "\033[31m",     # red
    logging.CRITICAL: "\033[1;31m",  # bold red
}
_RESET = "\033[0m"
_LEVEL_NAMES: dict[int, str] = {
    logging.DEBUG: "DBG",
    logging.INFO: "INF",
    logging.WARNING: "WRN",
    logging.ERROR: "ERR",
    logging.CRITICAL: "FTL",
}

_LOG_FORMAT = (
    "%(asctime)s | %(color)s%(levelname)-5s%(reset)s | %(name)s | %(message)s"
)
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


class _ColourFormatter(logging.Formatter):
    """Injects ANSI colour codes based on the log level."""

    def __init__(self, fmt: str | None = None, datefmt: str | None = None) -> None:
        super().__init__(fmt=fmt, datefmt=datefmt)

    def format(self, record: logging.LogRecord) -> str:  # noqa: A003
        record.color = _COLORS.get(record.levelno, "")
        record.reset = _RESET
        record.levelname = _LEVEL_NAMES.get(record.levelno, record.levelname)
        return super().format(record)


class _JsonFormatter(logging.Formatter):
    """Serialises log records to single-line JSON for file sinks."""

    def format(self, record: logging.LogRecord) -> str:  # noqa: A003
        payload: dict[str, Any] = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info and record.exc_info[0] is not None:
            payload["exception"] = self.formatException(record.exc_info)
        # Merge any extra structured fields passed via `extra={}`.
        for key in ("stage", "request_id", "latency_ms", "ad_id", "campaign_id"):
            val = getattr(record, key, None)
            if val is not None:
                payload[key] = val
        return json.dumps(payload, default=str)


# ── Singleton guard ─────────────────────────────────────────────────────
_configured = False


def _configure_root(log_level: str, log_file: Path | None) -> None:
    """Attach console + optional file handlers to the root logger."""
    global _configured  # noqa: PLW0603
    if _configured:
        return
    _configured = True

    root = logging.getLogger()
    root.setLevel(log_level.upper())

    # Console handler (coloured)
    console = logging.StreamHandler(sys.stderr)
    console.setFormatter(
        _ColourFormatter(fmt=_LOG_FORMAT, datefmt=_DATE_FORMAT),
    )
    root.addHandler(console)

    # File handler (JSON) – only when a path is supplied.
    if log_file is not None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        fh = logging.FileHandler(log_file, encoding="utf-8")
        fh.setFormatter(_JsonFormatter())
        root.addHandler(fh)


def get_logger(
    name: str,
    *,
    log_level: str | None = None,
    log_file: Path | str | None = None,
) -> logging.Logger:
    """Return a named logger, initialising handlers on first call.

    Parameters
    ----------
    name:
        Typically ``__name__`` of the calling module.
    log_level:
        Override the root log level (only effective on the first call).
    log_file:
        If provided, a JSON-lines log file is written at this path.
    """
    from backend.config.settings import settings  # deferred to avoid circular import

    effective_level = log_level or settings.LOG_LEVEL
    effective_file = Path(log_file) if log_file else None
    _configure_root(effective_level, effective_file)
    return logging.getLogger(name)
