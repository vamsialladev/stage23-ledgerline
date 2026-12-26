"""Every path the application reads or writes, in one place."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(os.environ.get("MERIDIAN_ROOT", Path(__file__).resolve().parents[1]))
CONFIG = ROOT / "config"
CONTRACTS = ROOT / "contracts"
FEEDS = ROOT / "fixtures" / "stage-23"
SCENARIO_FIXTURES = ROOT / "fixtures" / "scenarios"


def out_root() -> Path:
    """Where generated files go. Tests point this at a temporary folder."""
    return Path(os.environ.get("MERIDIAN_OUT", ROOT))


def reports() -> Path:
    return out_root() / "reports" / "stage-23"


def exports() -> Path:
    return out_root() / "exports" / "stage-23"


def snapshot() -> Path:
    return out_root() / "dist" / "snapshot"


def db_path() -> Path:
    return Path(os.environ.get("MERIDIAN_DB", ROOT / "var" / "meridian.db"))
