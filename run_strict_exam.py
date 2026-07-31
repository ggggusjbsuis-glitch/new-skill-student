from __future__ import annotations

import argparse
from pathlib import Path

from examiner.auditor import audit_output
from examiner.report_builder import write_report
from examiner.strict_scoring import apply_strict_calibration


def main() -> int:
    parser = argparse.ArgumentParser(description="Strictly audit a bioinformatics Skill output directory.")
    parser.add_argument("audit", help="fixed command name for output-audit mode")
    parser.add_argument("--output", required=True, type=Path, help="analysis output directory")
    parser.add_argument("--report-dir", required=True, type=Path, help="directory for generated examiner reports")
    args = parser.parse_args()

    result = apply_strict_calibration(audit_output(args.output))
    markdown_path, json_path = write_report(result, args.report_dir)
    print(f"score={result.score}/100 grade={result.grade}")
    print(f"report={markdown_path}")
    print(f"results={json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
