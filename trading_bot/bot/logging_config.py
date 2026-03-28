"""
logging_config.py
-----------------
Configures dual-output logging:
  - Console  : human-readable, coloured via rich
  - File     : structured JSON-like records → logs/trading_bot.log
"""

import logging
import os
from pathlib import Path

# ── Directory ────────────────────────────────────────────────────────────────
LOGS_DIR = Path(__file__).resolve().parent.parent / "logs"
LOGS_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOGS_DIR / "trading_bot.log"

# ── Formatters ───────────────────────────────────────────────────────────────
_FILE_FMT = (
    "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
)
_CONSOLE_FMT = "%(levelname)-8s %(message)s"


def setup_logging(level: int = logging.DEBUG) -> logging.Logger:
    """
    Initialise and return the root 'trading_bot' logger.
    Safe to call multiple times – handlers are only added once.
    """
    logger = logging.getLogger("trading_bot")

    if logger.handlers:
        return logger  # already configured

    logger.setLevel(level)

    # ── File handler ─────────────────────────────────────────────────────────
    fh = logging.FileHandler(LOG_FILE, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter(_FILE_FMT, datefmt="%Y-%m-%dT%H:%M:%S"))

    # ── Console handler (plain, no rich dependency on the logger itself) ──────
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(logging.Formatter(_CONSOLE_FMT))

    logger.addHandler(fh)
    logger.addHandler(ch)
    logger.propagate = False

    return logger


# Convenience: module-level logger ready to import anywhere
logger = setup_logging()
