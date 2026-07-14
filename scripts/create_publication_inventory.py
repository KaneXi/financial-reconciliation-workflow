"""Create a stable publication-file inventory."""

from __future__ import annotations

import sys
from pathlib import Path


EXCLUDED_PARTS = {".eggs", ".git", ".pytest_cache", ".venv", "__pycache__", "node_modules", "work"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo"}
EXCLUDED_FILENAMES = {"evidence_matching_summary.csv", "normalized_transactions.csv", "report_data.json", "run_manifest.json"}


def main() -> int:
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd().resolve()
    output = root / "sample_outputs" / "publication_files.txt"
    files = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path == output:
            continue
        relative = path.relative_to(root)
        if any(part in EXCLUDED_PARTS or part.endswith(".egg-info") for part in relative.parts):
            continue
        if path.name in EXCLUDED_FILENAMES:
            continue
        if path.suffix.lower() in EXCLUDED_SUFFIXES or path.name.endswith(".inspect.ndjson"):
            continue
        files.append(relative.as_posix())
    output.write_text("\n".join(files + [output.relative_to(root).as_posix()]) + "\n", encoding="utf-8")
    print(f"Publication inventory contains {len(files) + 1} files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
