from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from examiner.case_verdict import judge_case
from examiner.fixture_black_box_runner import run_fixture_black_box
from examiner.orchestrator import evaluate_case_output
from examiner.report_builder import write_report


CASES = ("normal_scrna", "missing_metadata", "course_path_contamination")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the main Skill adapter against the core regression suite.")
    parser.add_argument("--case-root", default=Path("cases"), type=Path)
    parser.add_argument("--fixture-root", default=Path("fixtures"), type=Path)
    parser.add_argument("--run-root", required=True, type=Path)
    parser.add_argument("--adapter", default=Path("main_skill_adapter.py"), type=Path)
    args = parser.parse_args()
    if args.run_root.exists() and any(args.run_root.iterdir()):
        raise FileExistsError(f"Refusing to overwrite a non-empty regression run root: {args.run_root}")
    args.run_root.mkdir(parents=True, exist_ok=True)

    verdicts = []
    for case_id in CASES:
        case_path = args.case_root / case_id / "case.json"
        tool_result = run_fixture_black_box(case_path, args.fixture_root, args.run_root, [sys.executable, str(args.adapter.resolve())])
        case_root = args.run_root / case_id
        result = evaluate_case_output(Path(tool_result.output_dir), case_path)
        _, evaluation_path = write_report(result, case_root / "exam_report")
        verdict = judge_case(case_path, Path(tool_result.output_dir), evaluation_path)
        (case_root / "case_verdict.json").write_text(json.dumps(verdict, ensure_ascii=False, indent=2), encoding="utf-8")
        verdicts.append(verdict)

    passed = sum(item["verdict"] == "PASS" for item in verdicts)
    suite = {"total_cases": len(verdicts), "passed_cases": passed, "failed_cases": len(verdicts) - passed, "verdicts": verdicts}
    report_dir = args.run_root / "suite_report"
    report_dir.mkdir(exist_ok=True)
    (report_dir / "suite_results.json").write_text(json.dumps(suite, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# Main Skill Adapter Regression Suite", "", f"- Passed: **{passed}/{len(verdicts)}**", "", "| Case | Verdict | Analysis score |", "|---|---|---:|"]
    for item in verdicts:
        lines.append(f"| {item['case_id']} | {item['verdict']} | {item['analysis_score']}/100 ({item['analysis_grade']}) |")
    (report_dir / "suite_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"passed={passed}/{len(verdicts)}")
    print(f"report={report_dir / 'suite_report.md'}")
    return 0 if passed == len(verdicts) else 1


if __name__ == "__main__":
    raise SystemExit(main())
