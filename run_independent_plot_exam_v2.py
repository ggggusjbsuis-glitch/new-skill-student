from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path


def configure_pdf_renderer() -> None:
    """Expose the bundled Poppler override when this evaluator runs in Codex's Python runtime."""
    override = Path(sys.executable).resolve().parent.parent / "bin" / "override"
    if override.is_dir():
        os.environ["PATH"] = str(override) + os.pathsep + os.environ.get("PATH", "")


def main() -> int:
    configure_pdf_renderer()
    from examiner.auditor import audit_output
    from examiner.plot_grader import grade_plots
    from examiner.report_builder import write_report
    from examiner.strict_scoring import apply_strict_calibration

    parser = argparse.ArgumentParser(description="Validate PDF and PNG outputs with bundled-renderer discovery.")
    parser.add_argument("audit", help="fixed command name")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--report-dir", required=True, type=Path)
    args = parser.parse_args()
    result = grade_plots(apply_strict_calibration(audit_output(args.output)))
    markdown_path, json_path = write_report(result, args.report_dir)
    print(f"score={result.score}/100 grade={result.grade}")
    print(f"report={markdown_path}")
    print(f"results={json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
