"""Audit every file proposed in the publication inventory."""

from __future__ import annotations

import ast
import csv
import hashlib
import json
import re
import sys
import tomllib
import zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree


TEXT_SUFFIXES = {".csv", ".html", ".json", ".md", ".mjs", ".py", ".toml", ".txt"}
EXCLUDED_PARTS = {".eggs", ".git", ".pytest_cache", ".venv", "__pycache__", "node_modules", "work"}
CJK_PATTERN = re.compile(r"[\u3400-\u9fff]")
MAC_PATH_PATTERN = re.compile(r"/(?:Users|Volumes|private|home)/[^\s\"'<>]+")
WINDOWS_PATH_PATTERN = re.compile(r"[A-Za-z]:\\(?:[^\\\s]+\\)*[^\\\s]*")
DANGEROUS_REPORT_CLAIMS = re.compile(
    r"(?i)\b(?:taxable|non-taxable|illegal|fraud|tax evasion|valid revenue|invalid revenue)\b"
    r"|proved a tax authority wrong|reduced a real tax obligation|reached accounting conclusions automatically"
)
REMOTE_HTML_RESOURCE = re.compile(r"(?i)(?:src|href)\s*=\s*[\"'](?:https?:)?//")


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def audit_office(path: Path, relative: str) -> list[str]:
    issues: list[str] = []
    namespace = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    try:
        with zipfile.ZipFile(path) as archive:
            names = set(archive.namelist())
            if any(name.startswith("xl/media/") for name in names):
                issues.append(f"{relative}: embedded media")
            if any(name.startswith("xl/externalLinks/") for name in names):
                issues.append(f"{relative}: external workbook link")
            workbook_root = ElementTree.fromstring(archive.read("xl/workbook.xml"))
            sheets = workbook_root.findall(f".//{namespace}sheet")
            if any(sheet.attrib.get("state", "visible") != "visible" for sheet in sheets):
                issues.append(f"{relative}: hidden worksheet")
            if "docProps/core.xml" in names:
                metadata = archive.read("docProps/core.xml").decode("utf-8", errors="ignore")
                if re.search(r"<(?:dc:creator|cp:lastModifiedBy)>\s*[^<\s]", metadata):
                    issues.append(f"{relative}: personal Office metadata")
    except (KeyError, zipfile.BadZipFile, ElementTree.ParseError):
        issues.append(f"{relative}: invalid Office package")
    return issues


def audit_csv(path: Path, relative: str) -> list[str]:
    issues: list[str] = []
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    sensitive_fields = {"account_name", "counterparty_name", "evidence_source"}
    identifier_fields = {field for field in (rows[0] if rows else {}) if field.endswith("_id")}
    for row_number, row in enumerate(rows, start=2):
        for field in sensitive_fields.intersection(row):
            value = (row.get(field) or "").strip()
            if value and not value.startswith("Synthetic "):
                issues.append(f"{relative}: non-synthetic name in row {row_number}")
        for field in identifier_fields:
            value = (row.get(field) or "").strip()
            if value and not value.startswith("SYN-"):
                issues.append(f"{relative}: non-synthetic identifier in row {row_number}")
        if "transaction_date" in row and row["transaction_date"] and not row["transaction_date"].startswith("2032-"):
            issues.append(f"{relative}: date outside fictional scenario year in row {row_number}")
    return issues


def main() -> int:
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd().resolve()
    inventory_path = root / "sample_outputs" / "publication_files.txt"
    inventory = [line.strip() for line in inventory_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    issues: list[str] = []
    counts: Counter[str] = Counter()
    hashes: dict[str, list[str]] = {}

    for relative in inventory:
        path = root / relative
        if not path.is_file():
            issues.append(f"{relative}: inventory entry is missing")
            continue
        if any(part in EXCLUDED_PARTS or part.endswith(".egg-info") for part in Path(relative).parts):
            issues.append(f"{relative}: local-only path is proposed")
        counts[path.suffix.lower() or "no_extension"] += 1
        hashes.setdefault(digest(path), []).append(relative)
        if path.suffix.lower() in TEXT_SUFFIXES or path.name in {"LICENSE", ".gitignore"}:
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                issues.append(f"{relative}: non-UTF-8 text")
                continue
            if CJK_PATTERN.search(text):
                issues.append(f"{relative}: non-English character")
            if MAC_PATH_PATTERN.search(text) or WINDOWS_PATH_PATTERN.search(text):
                issues.append(f"{relative}: user-specific absolute path")
            if ("SOURCE_" + "FILE_") in text:
                issues.append(f"{relative}: confidential lineage identifier")
            if path.suffix.lower() in {".html", ".md"} and DANGEROUS_REPORT_CLAIMS.search(text):
                issues.append(f"{relative}: misleading or prohibited claim")
            if path.suffix.lower() == ".html" and REMOTE_HTML_RESOURCE.search(text):
                issues.append(f"{relative}: remote HTML resource")
            try:
                if path.suffix.lower() == ".json":
                    json.loads(text)
                elif path.suffix.lower() == ".toml":
                    tomllib.loads(text)
                elif path.suffix.lower() == ".py":
                    ast.parse(text)
            except (SyntaxError, json.JSONDecodeError, tomllib.TOMLDecodeError) as exc:
                issues.append(f"{relative}: parse error ({type(exc).__name__})")
            if path.suffix.lower() == ".csv":
                issues.extend(audit_csv(path, relative))
        if path.suffix.lower() == ".xlsx":
            issues.extend(audit_office(path, relative))

    duplicate_groups = [paths for paths in hashes.values() if len(paths) > 1]
    if duplicate_groups:
        issues.extend(f"Duplicate publication files: {', '.join(paths)}" for paths in duplicate_groups)

    payload = {
        "status": "pass" if not issues else "fail",
        "file_count": len(inventory),
        "files_by_suffix": dict(sorted(counts.items())),
        "duplicate_group_count": len(duplicate_groups),
        "issue_count": len(issues),
        "issues": issues,
    }
    output = root / "sample_outputs" / "validation" / "publication_audit_report.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0 if not issues else 1


if __name__ == "__main__":
    raise SystemExit(main())
