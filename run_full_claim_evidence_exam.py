from __future__ import annotations

import argparse
from pathlib import Path

from examiner.auditor import audit_output
from examiner.plot_grader_v4 import grade_plots
from examiner.report_builder import write_report
from examiner.report_claim_grader import grade_report_claims
from examiner.strict_scoring import apply_strict_calibration
from examiner.table_grader import grade_deg_tables


def main() -> int:
    parser = argparse.ArgumentParser(description="Run structural, evidence, and report-claim grading.")
    parser.add_argument("audit", help="fixed command name")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--report-dir", required=True, type=Path)
    args = parser.parse_args()
    result = audit_output(args.output)
    result = apply_strict_calibration(result)
    result = grade_deg_tables(result)
    result = grade_plots(result)
    result = grade_report_claims(result)
    markdown_path, json_path = write_report(result, args.report_dir)
    print(f"score={result.score}/100 grade={result.grade}")
    print(f"report={markdown_path}")
    print(f"results={json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
