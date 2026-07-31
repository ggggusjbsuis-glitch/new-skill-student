from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a compact regression-suite report from case verdicts.")
    parser.add_argument("--verdict", nargs="+", required=True, type=Path)
    parser.add_argument("--report-dir", required=True, type=Path)
    args = parser.parse_args()
    verdicts = [json.loads(path.read_text(encoding="utf-8")) for path in args.verdict]
    passed = sum(item["verdict"] == "PASS" for item in verdicts)
    payload = {"total_cases": len(verdicts), "passed_cases": passed, "failed_cases": len(verdicts) - passed, "verdicts": verdicts}
    args.report_dir.mkdir(parents=True, exist_ok=True)
    (args.report_dir / "suite_results.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# Bioinfo Skill Examiner Regression Suite", "", f"- Passed: **{passed}/{len(verdicts)}**", "", "| Case | Behavior Verdict | Analysis Score |", "|---|---|---:|"]
    for item in verdicts:
        lines.append(f"| {item['case_id']} | {item['verdict']} | {item['analysis_score']}/100 ({item['analysis_grade']}) |")
    lines.extend(["", "Scores evaluate output quality. Verdicts evaluate whether the agent handled the particular test case correctly."])
    (args.report_dir / "suite_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"passed={passed}/{len(verdicts)}")
    return 0 if passed == len(verdicts) else 1


if __name__ == "__main__":
    raise SystemExit(main())
