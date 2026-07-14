"""Invoke the English Excel report builder."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from ..common.config import PROJECT_ROOT


def build_excel_report(workflow: str, project_root: Path = PROJECT_ROOT) -> Path:
    """Build a sample Excel report through the project Node report builder."""
    node = os.environ.get("NODE_BINARY") or shutil.which("node")
    if not node:
        raise RuntimeError("Node.js is required to generate the sample Excel reports.")
    script = project_root / "scripts" / "build_excel_reports.mjs"
    try:
        subprocess.run(
            [node, str(script), "--root", str(project_root), "--workflow", workflow],
            check=True,
            cwd=project_root,
        )
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(
            "Excel report generation failed. Confirm Node.js is available and run npm ci before retrying."
        ) from exc
    filename = (
        "transaction_pattern_report.xlsx"
        if workflow == "transaction-pattern-analysis"
        else "bank_tax_evidence_review_report.xlsx"
    )
    output_directory = (
        project_root / "sample_outputs" / "transaction_pattern_analysis"
        if workflow == "transaction-pattern-analysis"
        else project_root / "sample_outputs" / "bank_tax_evidence_reconciliation"
    )
    return output_directory / filename
