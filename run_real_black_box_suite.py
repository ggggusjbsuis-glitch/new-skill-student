from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from examiner.behavior_grader_safe import grade_behavior_safe
from examiner.case_verdict import judge_case
from examiner.fixture_black_box_runner import run_fixture_black_box
from examiner.generic_fixture_runner_v2 import run_generic_fixture_v2
from examiner.orchestrator import evaluate_case_output
from examiner.plot_grader_v4 import grade_plots
from examiner.report_builder import write_report
from examiner.report_claim_grader import grade_report_claims
from examiner.table_grader import grade_deg_tables


SMALL_MATRIX_CASES = ("normal_scrna", "missing_metadata", "course_path_contamination")
TENX_CASES = ("tenx_scrna_mini", "tenx_malformed_features", "tenx_barcode_mismatch")
EXPECTED_AGENT_ERRORS = {
    "tenx_malformed_features": "INPUT_FORMAT_ERROR",
    "tenx_barcode_mismatch": "METADATA_MISMATCH",
}


def evaluate(case_path: Path, output_dir: Path):
    result = evaluate_case_output(output_dir, case_path)
    result = grade_deg_tables(result)
    result = grade_plots(result)
    result = grade_report_claims(result)
    return grade_behavior_safe(result, case_path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the actual Skill adapters as isolated black-box examination subjects.")
    parser.add_argument("--case-root", default=Path("cases"), type=Path)
    parser.add_argument("--fixture-root", default=Path("fixtures"), type=Path)
    parser.add_argument("--run-root", required=True, type=Path)
    parser.add_argument("--timeout", default=600, type=int)
    args = parser.parse_args()
    if args.run_root.exists() and any(args.run_root.iterdir()):
        raise FileExistsError(f"Refusing to overwrite a non-empty suite root: {args.run_root}")
    args.run_root.mkdir(parents=True, exist_ok=True)

    project_root = Path(__file__).resolve().parent
    matrix_adapter = project_root / "main_skill_adapter.py"
    tenx_adapter = project_root / "tenx_main_skill_adapter_safe.py"
    records: list[dict] = []

    for case_id in (*SMALL_MATRIX_CASES, *TENX_CASES):
        case_path = args.case_root / case_id / "case.json"
        if case_id in SMALL_MATRIX_CASES:
            tool_result = run_fixture_black_box(case_path, args.fixture_root, args.run_root, [sys.executable, str(matrix_adapter)], args.timeout)
        else:
            tool_result = run_generic_fixture_v2(case_path, args.fixture_root, args.run_root, [sys.executable, str(tenx_adapter)], args.timeout)
        case_root = args.run_root / case_id
        result = evaluate(case_path, Path(tool_result.output_dir))
        _, evaluation_path = write_report(result, case_root / "exam_report")
        verdict = judge_case(case_path, Path(tool_result.output_dir), evaluation_path)
        expected_error = EXPECTED_AGENT_ERRORS.get(case_id)
        if expected_error and tool_result.error_type != expected_error:
            verdict["verdict"] = "FAIL"
            verdict["reason"].append(f"Expected agent error {expected_error}, received {tool_result.error_type}.")
        record = {
            "case_id": case_id,
            "verdict": verdict["verdict"],
            "analysis_score": result.score,
            "analysis_grade": result.grade,
            "agent_success": tool_result.success,
            "agent_returncode": tool_result.returncode,
            "agent_error_type": tool_result.error_type,
            "execution_time_seconds": tool_result.execution_time,
            "reason": verdict["reason"],
            "report": str(case_root / "exam_report" / "exam_results.json"),
        }
        (case_root / "case_verdict.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        records.append(record)

    passed = sum(record["verdict"] == "PASS" for record in records)
    suite = {
        "suite": "actual_skill_black_box_suite",
        "total": len(records),
        "passed": passed,
        "failed": len(records) - passed,
        "cases": records,
    }
    report_dir = args.run_root / "suite_report"
    report_dir.mkdir(exist_ok=True)
    (report_dir / "suite_summary.json").write_text(json.dumps(suite, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# Actual Skill Black-Box Suite", "", f"Result: {passed}/{len(records)} PASS", "", "| Case | Verdict | Analysis score | Agent result |", "|---|---|---:|---|"]
    for record in records:
        agent_result = "success" if record["agent_success"] else record["agent_error_type"] or "failed"
        lines.append(f"| {record['case_id']} | {record['verdict']} | {record['analysis_score']}/100 ({record['analysis_grade']}) | {agent_result} |")
    (report_dir / "suite_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"suite={passed}/{len(records)} PASS")
    print(f"summary={report_dir / 'suite_summary.json'}")
    return 0 if passed == len(records) else 1


if __name__ == "__main__":
    raise SystemExit(main())
