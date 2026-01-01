"""Central logging configuration for ASTRA."""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path


def setup_logging() -> None:
    log_dir = Path("data/logs")
    log_dir.mkdir(parents=True, exist_ok=True)

    root = logging.getLogger()
    root.setLevel(logging.INFO)

    sh = logging.StreamHandler(sys.stderr)
    sh.setLevel(logging.WARNING)

    fh = RotatingFileHandler(log_dir / "astra.log", maxBytes=2_000_000, backupCount=4, encoding="utf-8")
    fh.setLevel(logging.INFO)

    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    sh.setFormatter(fmt)
    fh.setFormatter(fmt)

    root.handlers.clear()
    root.addHandler(sh)
    root.addHandler(fh)

    for noisy in ["chromadb", "urllib3", "playwright", "asyncio"]:
        logging.getLogger(noisy).setLevel(logging.WARNING)
