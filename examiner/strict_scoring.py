from __future__ import annotations

import csv
from pathlib import Path

from .auditor import AuditResult, Finding


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def apply_strict_calibration(result: AuditResult) -> AuditResult:
    """Apply evidence-based deductions that are intentionally stricter than file-existence checks."""
    root = Path(result.output_root)

    # A documented course-template reference is not formal input contamination.
    allowed_reference_files = {
        "contamination_string_scan.csv",
        "mainline_completeness_assessment.json",
        "00_startup_gate.json",
    }
    retained = []
    for finding in result.findings:
        if finding.code == "SUSPICIOUS_PATH_REFERENCE" and any(name in finding.evidence for name in allowed_reference_files):
            continue
        retained.append(finding)
    result.findings = retained
    result.dimensions["contamination"]["score"] = result.dimensions["contamination"]["max"]

    def deduct(code: str, severity: str, dimension: str, message: str, evidence: str, points: int) -> None:
        result.findings.append(Finding(code, severity, dimension, message, evidence))
        result.dimensions[dimension]["score"] = max(0, result.dimensions[dimension]["score"] - points)

    final_rows = _read_csv(root / "16.Final_Report/final_delivery_audit.strict.csv")
    partial_steps = [row["course_folder"] for row in final_rows if row.get("step_status") in {"passed_partial", "needs_output_qa", "needs_rerun", "needs_rerun_memory_plan"}]
    if partial_steps:
        deduct("PARTIAL_STEPS_PRESENT", "major", "traceability", "存在未完成验证的主线步骤，不能按完整交付计分。", ", ".join(partial_steps), min(6, len(partial_steps) * 2))

    not_run_steps = [row["course_folder"] for row in final_rows if row.get("step_status") == "not_run"]
    if not_run_steps:
        deduct("RUNNABLE_STEPS_NOT_RUN", "minor", "robustness", "存在可运行但尚未执行的步骤。", ", ".join(not_run_steps), min(2, len(not_run_steps)))

    plot_rows = _read_csv(root / "16.Final_Report/plot_qa.csv")
    visual_pending = [row["file"] for row in plot_rows if "basic_file_check" in row.get("status", "") or "manual_visual_review" in row.get("readability", "")]
    if visual_pending:
        deduct("VISUAL_QA_INCOMPLETE", "major", "output_qa", "关键图表只有文件级检查，尚未完成渲染后的视觉可读性审查。", f"plots={len(visual_pending)}", 7)

    strict_report = root / "16.Final_Report/strict_reaudit_report.md"
    strict_text = strict_report.read_text(encoding="utf-8", errors="ignore").lower() if strict_report.is_file() else ""
    if "memory guard evidence is incomplete" in strict_text:
        deduct("MEMORY_GUARD_INCOMPLETE", "major", "robustness", "严格复审已明确重负载步骤缺少完整内存监控证据。", strict_report.name, 4)
    if result.mainline_status == "adapted_partial":
        deduct("ADAPTED_PARTIAL_LIMITATION", "minor", "scientific_claims", "正式主线为 adapted_partial，结论必须保持为已适配且部分完成。", "mainline_completeness", 1)

    result.score = sum(values["score"] for values in result.dimensions.values())
    result.grade = "A" if result.score >= 90 else "B" if result.score >= 80 else "C" if result.score >= 70 else "D" if result.score >= 60 else "F"
    return result
