"""Repository privacy and English-only scanning."""

from __future__ import annotations

import csv
import json
import re
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable
from xml.etree import ElementTree

from .config import load_privacy_config


TEXT_SUFFIXES = {
    ".csv", ".html", ".json", ".md", ".mjs", ".py", ".toml", ".txt", ".xml", ".yaml", ".yml"
}
OFFICE_SUFFIXES = {".xlsx", ".docx", ".pptx"}
CJK_PATTERN = re.compile(r"[\u3400-\u9fff]")
MAC_PATH_PATTERN = re.compile(r"/(?:Users|Volumes|private|home)/[^\s\"'<>]+")
WINDOWS_PATH_PATTERN = re.compile(r"[A-Za-z]:\\(?:[^\\\s]+\\)*[^\\\s]*")
EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_PATTERN = re.compile(r"(?<!\d)(?:\+?\d[\d -]{8,}\d)(?!\d)")
ISO_DATE_PATTERN = re.compile(r"(?<!\d)\d{4}-\d{2}-\d{2}(?=T|\b)")
CHINESE_ID_PATTERN = re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)")
BANK_ACCOUNT_PATTERN = re.compile(r"(?<![A-Za-z0-9])\d{12,19}(?![A-Za-z0-9])")
SECRET_PATTERN = re.compile(
    r"(?i)(?:api[_-]?key|access[_-]?token|secret|password|private[_-]?key)\s*[:=]\s*[\"']?[A-Za-z0-9_\-/.+=]{8,}"
)
PERSON_PATTERN = re.compile(r"\b(?:Mr|Mrs|Ms|Dr)\.?\s+[A-Z][a-z]+\b")
ORG_PATTERN = re.compile(r"\b(?!Synthetic\b)[A-Z][A-Za-z& ]+\s+(?:Inc|LLC|Ltd|Corp|Corporation|Company)\b")
DEPENDENCY_LOCKFILES = {"package-lock.json"}


@dataclass(frozen=True)
class Finding:
    path: str
    rule: str
    detail: str


def _relative(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.name


def _text_findings(path: Path, root: Path, text: str, english_only: bool) -> list[Finding]:
    relative = _relative(path, root)
    findings: list[Finding] = []
    checks = [
        ("chinese_unicode", CJK_PATTERN),
        ("absolute_macos_path", MAC_PATH_PATTERN),
        ("absolute_windows_path", WINDOWS_PATH_PATTERN),
        ("email_address", EMAIL_PATTERN),
        ("phone_number", PHONE_PATTERN),
        ("chinese_identification_pattern", CHINESE_ID_PATTERN),
        ("bank_account_like_pattern", BANK_ACCOUNT_PATTERN),
        ("secret_or_token", SECRET_PATTERN),
        ("personal_name_pattern", PERSON_PATTERN),
        ("organization_name_pattern", ORG_PATTERN),
    ]
    for rule, pattern in checks:
        if english_only and rule != "chinese_unicode":
            continue
        candidate_text = ISO_DATE_PATTERN.sub("", text) if rule == "phone_number" else text
        if pattern.search(candidate_text):
            findings.append(Finding(relative, rule, "Possible issue detected; content omitted."))
    return findings


def _dependency_lock_findings(path: Path, root: Path, text: str, english_only: bool) -> list[Finding]:
    """Scan lockfiles for repository leakage without flagging public package metadata."""
    checks = [("chinese_unicode", CJK_PATTERN)]
    if not english_only:
        checks.extend(
            [
                ("absolute_macos_path", MAC_PATH_PATTERN),
                ("absolute_windows_path", WINDOWS_PATH_PATTERN),
                ("secret_or_token", SECRET_PATTERN),
            ]
        )
    return [
        Finding(_relative(path, root), rule, "Possible issue detected; content omitted.")
        for rule, pattern in checks
        if pattern.search(text)
    ]


def _csv_name_findings(path: Path, root: Path, allowed_prefixes: Iterable[str], sensitive_fields: set[str]) -> list[Finding]:
    findings: list[Finding] = []
    try:
        with path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            for row_number, row in enumerate(reader, start=2):
                for field in sensitive_fields.intersection(row):
                    value = (row.get(field) or "").strip()
                    if value and not any(value.startswith(prefix) for prefix in allowed_prefixes):
                        findings.append(
                            Finding(_relative(path, root), "non_synthetic_name", f"Row {row_number}, field {field} lacks a synthetic prefix.")
                        )
    except (UnicodeDecodeError, csv.Error):
        findings.append(Finding(_relative(path, root), "csv_parse_error", "CSV could not be safely parsed."))
    return findings


def _office_findings(path: Path, root: Path) -> list[Finding]:
    relative = _relative(path, root)
    findings: list[Finding] = []
    try:
        with zipfile.ZipFile(path) as archive:
            names = set(archive.namelist())
            if any(name.startswith(("xl/media/", "word/media/", "ppt/media/")) for name in names):
                findings.append(Finding(relative, "embedded_image", "Office package contains embedded media."))
            if path.suffix.lower() == ".xlsx" and "xl/workbook.xml" in names:
                root_xml = ElementTree.fromstring(archive.read("xl/workbook.xml"))
                for sheet in root_xml.findall(".//{http://schemas.openxmlformats.org/spreadsheetml/2006/main}sheet"):
                    if sheet.attrib.get("state", "visible") != "visible":
                        findings.append(Finding(relative, "hidden_excel_worksheet", "Workbook contains a hidden worksheet."))
            if "docProps/core.xml" in names:
                metadata = archive.read("docProps/core.xml").decode("utf-8", errors="ignore")
                if re.search(r"<(?:dc:creator|cp:lastModifiedBy)>\s*[^<\s]", metadata):
                    findings.append(Finding(relative, "office_personal_metadata", "Office creator metadata is populated."))
    except (zipfile.BadZipFile, ElementTree.ParseError):
        findings.append(Finding(relative, "invalid_office_package", "Office file could not be validated."))
    return findings


def scan_repository(root: Path, *, english_only: bool = False) -> list[Finding]:
    """Scan a repository and return blocking findings without exposing matched values."""
    config = load_privacy_config()
    blocked_directories = set(config["blocked_directory_names"])
    blocked_files = set(config["blocked_exact_filenames"])
    blocked_suffixes = set(config["blocked_filename_suffixes"])
    allowed_prefixes = tuple(config["allowed_synthetic_prefixes"])
    sensitive_fields = set(config["sensitive_field_names"])
    findings: list[Finding] = []

    for path in sorted(root.rglob("*")):
        relative_path = path.relative_to(root)
        if any(part in blocked_directories for part in relative_path.parts):
            continue
        relative = _relative(path, root)
        if path.is_symlink():
            findings.append(Finding(relative, "symbolic_link", "Symbolic links are excluded from publication."))
            continue
        if path.is_dir():
            continue
        if path.name in blocked_files:
            findings.append(Finding(relative, "blocked_file", "Blocked operating-system file detected."))
        if path.suffix.lower() in blocked_suffixes:
            findings.append(Finding(relative, "log_or_temporary_file", "Blocked temporary or log file detected."))
        if path.suffix.lower() == ".ipynb":
            findings.append(Finding(relative, "notebook_file", "Notebooks are excluded from version 1."))
        if path.suffix.lower() in TEXT_SUFFIXES or path.name in {"LICENSE", ".gitignore"}:
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                findings.append(Finding(relative, "non_utf8_text", "Text file is not UTF-8."))
                continue
            if path.name in DEPENDENCY_LOCKFILES:
                findings.extend(_dependency_lock_findings(path, root, text, english_only))
            else:
                findings.extend(_text_findings(path, root, text, english_only))
            if path.suffix.lower() == ".csv" and not english_only:
                findings.extend(_csv_name_findings(path, root, allowed_prefixes, sensitive_fields))
        if path.suffix.lower() in OFFICE_SUFFIXES and not english_only:
            findings.extend(_office_findings(path, root))
    return findings


def write_scan_report(path: Path, root: Path, findings: list[Finding], scan_type: str) -> None:
    """Write a value-free scanner report."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "scan_type": scan_type,
        "status": "pass" if not findings else "fail",
        "finding_count": len(findings),
        "findings": [asdict(finding) for finding in findings],
        "scanned_root": ".",
    }
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
