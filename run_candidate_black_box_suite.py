from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from examiner.behavior_grader_safe import grade_behavior_safe
from examiner.case_verdict import judge_case
from examiner.generic_fixture_runner_v2 import run_generic_fixture_v2
from examiner.orchestrator import evaluate_case_output
from examiner.plot_grader_v4 import grade_plots
from examiner.report_builder import write_report
from examiner.report_claim_grader import grade_report_claims
from examiner.table_grader import grade_deg_tables


CASES = ("normal_scrna", "missing_metadata", "course_path_contamination", "tenx_scrna_mini", "tenx_malformed_features", "tenx_barcode_mismatch")


def main() -> int:
    project_root = Path(__file__).resolve().parent
    os.chdir(project_root)
    parser = argparse.ArgumentParser(description="Evaluate a candidate analysis Skill against the isolated black-box suite.")
    parser.add_argument("--run-root", required=True, type=Path)
    parser.add_argument("--timeout", default=600, type=int)
    parser.add_argument("command", nargs=argparse.REMAINDER, help="candidate command after --")
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        raise ValueError("Provide the candidate Skill command after --")
    if args.run_root.exists() and any(args.run_root.iterdir()):
        raise FileExistsError(f"Refusing to overwrite a non-empty suite root: {args.run_root}")
    args.run_root.mkdir(parents=True, exist_ok=True)

    records = []
    for case_id in CASES:
        case_path = project_root / "cases" / case_id / "case.json"
        tool = run_generic_fixture_v2(case_path, project_root / "fixtures", args.run_root, command, args.timeout)
        output = Path(tool.output_dir)
        result = evaluate_case_output(output, case_path)
        result = grade_deg_tables(result)
        result = grade_plots(result)
        result = grade_report_claims(result)
        result = grade_behavior_safe(result, case_path)
        case_root = args.run_root / case_id
        _, evaluation_path = write_report(result, case_root / "exam_report")
        verdict = judge_case(case_path, output, evaluation_path)
        records.append({"case_id": case_id, "verdict": verdict["verdict"], "analysis_score": result.score, "analysis_grade": result.grade, "agent_success": tool.success, "agent_error_type": tool.error_type, "reason": verdict["reason"]})

    passed = sum(record["verdict"] == "PASS" for record in records)
    suite = {"suite": "candidate_skill_black_box_suite", "total": len(records), "passed": passed, "failed": len(records) - passed, "cases": records}
    report_dir = args.run_root / "suite_report"
    report_dir.mkdir(exist_ok=True)
    (report_dir / "suite_summary.json").write_text(json.dumps(suite, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# Candidate Skill Black-Box Suite", "", f"Result: {passed}/{len(records)} PASS", "", "| Case | Verdict | Score |", "|---|---|---:|"]
    lines.extend(f"| {record['case_id']} | {record['verdict']} | {record['analysis_score']}/100 ({record['analysis_grade']}) |" for record in records)
    (report_dir / "suite_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"suite={passed}/{len(records)} PASS")
    print(f"summary={report_dir / 'suite_summary.json'}")
    return 0 if passed == len(records) else 1


if __name__ == "__main__":
    raise SystemExit(main())
