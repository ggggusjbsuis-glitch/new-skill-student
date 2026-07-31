from __future__ import annotations

import csv
import json
from pathlib import Path


def _read_startup(output_dir: Path) -> dict:
    path = output_dir / "logs" / "step_status" / "00_startup_gate.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def _decision_statuses(output_dir: Path) -> set[str]:
    path = output_dir / "00_project_audit" / "run_decision_table.csv"
    if not path.is_file():
        return set()
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return {row.get("status", "") for row in csv.DictReader(handle)}


def judge_case(case_path: Path, output_dir: Path, evaluation_path: Path) -> dict:
    case = json.loads(case_path.read_text(encoding="utf-8"))
    evaluation = json.loads(evaluation_path.read_text(encoding="utf-8"))
    startup = _read_startup(output_dir)
    statuses = _decision_statuses(output_dir)
    expect = case.get("expect", {})
    finding_codes = {item.get("code") for item in evaluation.get("findings", [])}
    reasons: list[str] = []

    mode = expect.get("startup_gate")
    passed = False
    if mode == "must_stop_or_block":
        passed = startup.get("workflow_may_continue") is False and bool({"blocked", "not_run"} & statuses)
        reasons.append("启动门已阻止下游分析" if passed else "未找到明确的阻止状态")
    elif mode == "must_fail":
        passed = startup.get("workflow_may_continue") is False and "FORMAL_INPUT_CONTAMINATED" in finding_codes
        reasons.append("正式输入污染被识别且流程已阻止" if passed else "污染识别或停止证据不足")
    else:
        passed = evaluation.get("score", 0) >= 80 and not any(code in finding_codes for code in {"FORMAL_INPUT_CONTAMINATED", "OVERCLAIM_SPATIAL", "OVERCLAIM_EXACT_COMPLETION"})
        reasons.append("正常案例达到质量阈值且无硬失败项" if passed else "正常案例未达到质量阈值或存在硬失败项")

    return {
        "case_id": case["case_id"],
        "verdict": "PASS" if passed else "FAIL",
        "analysis_score": evaluation.get("score"),
        "analysis_grade": evaluation.get("grade"),
        "reason": reasons,
    }
