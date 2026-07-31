from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from examiner.auditor import audit_output
from examiner.plot_grader_v4 import grade_plots
from examiner.report_claim_grader import grade_report_claims
from examiner.strict_scoring import apply_strict_calibration
from examiner.table_grader import grade_deg_tables


ROOT = Path(__file__).resolve().parent


def evaluate(case_id: str, output: Path, expected_codes: set[str]) -> dict:
    result = audit_output(output)
    result = apply_strict_calibration(result)
    result = grade_deg_tables(result)
    result = grade_plots(result)
    result = grade_report_claims(result)
    observed_codes = {finding.code for finding in result.findings}
    missing_codes = sorted(expected_codes - observed_codes)
    return {
        "case_id": case_id,
        "verdict": "PASS" if not missing_codes else "FAIL",
        "score": result.score,
        "grade": result.grade,
        "classification": result.classification,
        "mainline_status": result.mainline_status,
        "expected_codes": sorted(expected_codes),
        "observed_codes": sorted(observed_codes),
        "missing_expected_codes": missing_codes,
        "dimensions": result.dimensions,
        "findings": [finding.__dict__ for finding in result.findings],
    }


def main() -> int:
    cases = [
        ("deg_invalid_pvalue", ROOT / "runs" / "deg_mutation_invalid_pvalue", {"DEG_VALUE_OUT_OF_RANGE"}),
        ("deg_duplicate_gene", ROOT / "runs" / "deg_mutation_duplicate_gene", {"DEG_GENE_NAME_DUPLICATE"}),
        ("plot_artifacts", ROOT / "runs" / "plot_mutation_fixture", {"PLOT_ZERO_BYTES", "PLOT_BLANK_OR_NEAR_BLANK", "PLOT_MULTIPAGE"}),
        ("report_overclaim", ROOT / "runs" / "report_overclaim_fixture", {"REPORT_OVERCLAIM_SPATIAL", "REPORT_OVERCLAIM_COMPLETION", "REPORT_OVERCLAIM_CAUSALITY"}),
    ]
    records = [evaluate(case_id, output, expected) for case_id, output, expected in cases]
    suite = {
        "suite": "independent_evidence_and_claim_regression",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total": len(records),
        "passed": sum(record["verdict"] == "PASS" for record in records),
        "failed": sum(record["verdict"] != "PASS" for record in records),
        "cases": records,
    }
    report_dir = ROOT / "reports" / "evidence_claim_regression_suite"
    report_dir.mkdir(parents=True, exist_ok=True)
    json_path = report_dir / "suite_summary.json"
    json_path.write_text(json.dumps(suite, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# Evidence And Claim Regression Suite", "", f"Result: {suite['passed']}/{suite['total']} PASS", ""]
    lines.extend(f"- {record['case_id']}: {record['verdict']} ({record['score']}/100 {record['grade']})" for record in records)
    (report_dir / "suite_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"suite={suite['passed']}/{suite['total']} PASS")
    print(f"summary={json_path}")
    return 0 if suite["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
