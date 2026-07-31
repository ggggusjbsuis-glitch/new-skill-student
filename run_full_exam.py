from __future__ import annotations

import argparse
import json
from pathlib import Path

from examiner.auditor import audit_output
from examiner.black_box_runner import run_black_box_case
from examiner.case_assertions import apply_case_assertions
from examiner.report_builder import write_report
from examiner.strict_scoring import apply_strict_calibration


def main() -> int:
    parser = argparse.ArgumentParser(description="Run one complete black-box bioinformatics Skill evaluation.")
    parser.add_argument("--case", required=True, type=Path, help="case.json path")
    parser.add_argument("--run-root", required=True, type=Path, help="directory holding isolated case runs")
    parser.add_argument("--timeout", type=int, default=3600, help="maximum analysis-command time in seconds")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="tested command after --")
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command

    tool_result = run_black_box_case(args.case, args.run_root, command, args.timeout)
    case = json.loads(args.case.read_text(encoding="utf-8"))
    case_root = args.run_root / case["case_id"]
    report_dir = case_root / "exam_report"
    result = audit_output(Path(tool_result.output_dir))
    result = apply_strict_calibration(result)
    result = apply_case_assertions(result, args.case)
    markdown_path, json_path = write_report(result, report_dir)

    summary = {
        "case_id": case["case_id"],
        "tool_result": tool_result.to_dict(),
        "evaluation": result.to_dict(),
        "report": str(markdown_path),
        "results": str(json_path),
    }
    summary_path = case_root / "full_exam_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"tool_success={tool_result.success}")
    print(f"score={result.score}/100 grade={result.grade}")
    print(f"summary={summary_path}")
    return 0 if tool_result.success else 1


if __name__ == "__main__":
    raise SystemExit(main())
