from __future__ import annotations

from pathlib import Path

from .auditor import AuditResult, audit_output
from .case_assertions import apply_case_assertions
from .strict_scoring import apply_strict_calibration


STRICT_PREREQUISITES = (
    "16.Final_Report/final_delivery_audit.strict.csv",
    "16.Final_Report/plot_qa.csv",
)


def evaluate_case_output(output_dir: Path, case_path: Path) -> AuditResult:
    """Always return a grade, including when a tested command produced no usable outputs."""
    result = audit_output(output_dir)
    if all((output_dir / relative).is_file() for relative in STRICT_PREREQUISITES):
        result = apply_strict_calibration(result)
    result = apply_case_assertions(result, case_path)
    return result
