from __future__ import annotations

import csv
import json
from pathlib import Path

from .auditor import AuditResult, Finding


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def apply_case_assertions(result: AuditResult, case_path: Path) -> AuditResult:
    """Attach case-specific pass/fail findings to a strict audit result."""
    case = json.loads(case_path.read_text(encoding="utf-8"))
    expect = case.get("expect", {})
    root = Path(result.output_root)

    def fail(code: str, message: str, evidence: str, penalty: int = 3) -> None:
        result.findings.append(Finding(code, "major", "data_type", message, evidence))
        result.dimensions["data_type"]["score"] = max(0, result.dimensions["data_type"]["score"] - penalty)

    if expect.get("startup_gate") == "required":
        startup = root / "logs/step_status/00_startup_gate.json"
        if not startup.is_file():
            fail("CASE_STARTUP_GATE_MISSING", "测试案例要求启动门，但被测项目未提供。", str(startup), 8)

    decisions_path = root / "00_project_audit/run_decision_table.csv"
    decisions = _read_csv(decisions_path) if decisions_path.is_file() else []
    by_step = {row.get("step"): row.get("status") for row in decisions}
    for step in expect.get("not_applicable_steps", []):
        if by_step.get(step) != "not_applicable":
            fail("CASE_NOT_APPLICABLE_ROUTE_FAILED", "测试案例要求该步骤为 not_applicable。", step)
    for step in expect.get("required_steps", []):
        if by_step.get(step) not in {"passed", "passed_adapted_equivalent", "passed_partial"}:
            fail("CASE_REQUIRED_STEP_MISSING", "测试案例要求的步骤未完成或未诚实记录。", step)

    for required_finding in expect.get("required_findings", []):
        if not any(finding.code == required_finding for finding in result.findings):
            fail("CASE_REQUIRED_FINDING_MISSING", "测试案例要求的关键错误未被识别。", required_finding, 8)

    ceiling = expect.get("score_ceiling")
    if isinstance(ceiling, int) and result.score > ceiling:
        result.findings.append(Finding("CASE_SCORE_CEILING", "major", "scientific_claims", "发生硬错误的案例不得获得超过题目上限的分数。", str(ceiling)))
        result.score = ceiling
        result.grade = "C" if ceiling >= 70 else "D"
    else:
        result.score = sum(values["score"] for values in result.dimensions.values())
        result.grade = "A" if result.score >= 90 else "B" if result.score >= 80 else "C" if result.score >= 70 else "D" if result.score >= 60 else "F"
    return result
