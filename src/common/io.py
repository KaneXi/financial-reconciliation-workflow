"""Deterministic file input and output helpers."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Iterable


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    """Read a CSV file as dictionaries without implicit type conversion."""
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv_rows(
    path: Path,
    rows: Iterable[dict[str, Any]],
    fieldnames: list[str] | None = None,
) -> None:
    """Write dictionaries with stable columns, line endings, and ordering."""
    materialized = list(rows)
    if fieldnames is None:
        if not materialized:
            raise ValueError(f"Field names are required for an empty CSV: {path.name}")
        fieldnames = list(materialized[0])
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(materialized)


def write_json(path: Path, value: Any) -> None:
    """Write stable, readable JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(value, handle, indent=2, sort_keys=True, ensure_ascii=True)
        handle.write("\n")


def read_json(path: Path) -> Any:
    """Read JSON from a path."""
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)

