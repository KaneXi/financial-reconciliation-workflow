"""Remove local caches and non-public validation artifacts created by this project."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path


def main() -> int:
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd().resolve()
    removable_directories = {
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".cache",
        ".npm",
        ".venv",
        "__pycache__",
        "financial_reconciliation_workflow.egg-info",
        "work",
    }
    for path in sorted(root.rglob("*"), reverse=True):
        if path.is_dir() and path.name in removable_directories:
            shutil.rmtree(path, ignore_errors=True)
    node_modules = root / "node_modules"
    if node_modules.is_symlink():
        node_modules.unlink()
    elif node_modules.is_dir():
        shutil.rmtree(node_modules, ignore_errors=True)
    for path in root.rglob("*.inspect.ndjson"):
        path.unlink()
    internal_output_names = {
        "evidence_matching_summary.csv",
        "normalized_transactions.csv",
        "report_data.json",
        "run_manifest.json",
    }
    for path in (root / "sample_outputs").rglob("*"):
        if path.is_file() and path.name in internal_output_names:
            path.unlink()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
