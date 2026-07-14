"""Configuration loading for the synthetic public project."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = PROJECT_ROOT / "config"
SYNTHETIC_DATA_DIR = PROJECT_ROOT / "data" / "synthetic"
SAMPLE_OUTPUT_DIR = PROJECT_ROOT / "sample_outputs"


def load_json(path: Path) -> dict[str, Any]:
    """Load a UTF-8 JSON object."""
    with path.open("r", encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object in {path.name}.")
    return value


def load_schema() -> dict[str, Any]:
    """Load the canonical public schema."""
    return load_json(CONFIG_DIR / "canonical_schema.json")


def load_rules() -> dict[str, Any]:
    """Load fictional demonstration rules and thresholds."""
    return load_json(CONFIG_DIR / "demo_rules.json")


def load_privacy_config() -> dict[str, Any]:
    """Load privacy-scanner configuration."""
    return load_json(CONFIG_DIR / "privacy_patterns.json")

