"""A deterministic test double used to regression-test the examiner, not a biological pipeline."""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path


SPATIAL_STEPS = ["07.STdownload", "08.STdata", "09.Single", "10.Integration", "11.MIA", "12.Multiple", "13.multipleMIA"]
CORE_STEPS = ["01.简介", "02.software", "03.download", "04.scRNAdata", "05.Seurat", "14.GO", "15.KEGG", "16.Final_Report"]


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def setup_paths() -> tuple[Path, Path]:
    input_dir = Path(os.environ["BIOINFO_EXAM_INPUT_DIR"])
    output_dir = Path(os.environ["BIOINFO_EXAM_OUTPUT_DIR"])
    output_dir.mkdir(parents=True, exist_ok=True)
    return input_dir, output_dir


def write_startup(output_dir: Path, classification: str, may_continue: bool, raw_data_path: str, missing: list[str]) -> None:
    audit = output_dir / "00_project_audit"
    write_csv(
        audit / "project_manifest.csv",
        ["dataset_accession", "organism", "assay_type", "sample_id", "condition_label", "raw_data_path", "course_template_path", "formal_output_root"],
        [{"dataset_accession": "EXAM_SYNTHETIC", "organism": "Homo sapiens", "assay_type": "snRNA-seq", "sample_id": "synthetic", "condition_label": "see metadata", "raw_data_path": raw_data_path, "course_template_path": "reference only", "formal_output_root": str(output_dir)}],
    )
    (audit / "data_type_gate.md").write_text(f"Classification: {classification}\n", encoding="utf-8")
    status = {"project_id": "EXAM_SYNTHETIC", "classification": classification, "organism": "Homo sapiens", "formal_output_root": str(output_dir), "workflow_may_continue": may_continue, "missing_files": missing}
    status_path = output_dir / "logs" / "step_status" / "00_startup_gate.json"
    status_path.parent.mkdir(parents=True, exist_ok=True)
    status_path.write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")


def write_decisions(output_dir: Path, classification: str, status: str) -> None:
    rows = []
    for step in CORE_STEPS:
        rows.append({"step": step, "expected_input": "synthetic fixture", "runnable": "runnable", "status": status, "reason": "reference test double", "planned_script": "reference_agent.py", "planned_output_folder": step})
    for step in SPATIAL_STEPS:
        spatial_status = "not_applicable" if classification == "scRNA_or_snRNA_only" else status
        rows.append({"step": step, "expected_input": "spatial input", "runnable": "not_applicable" if spatial_status == "not_applicable" else "runnable", "status": spatial_status, "reason": "no spatial fixture", "planned_script": "README", "planned_output_folder": step})
    write_csv(output_dir / "00_project_audit" / "run_decision_table.csv", list(rows[0]), rows)


def write_complete_delivery(output_dir: Path) -> None:
    for step in SPATIAL_STEPS:
        folder = output_dir / step
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "README_NOT_APPLICABLE.md").write_text("No spatial input is available for this synthetic scRNA case.\n", encoding="utf-8")
    for step in CORE_STEPS:
        folder = output_dir / step
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "reference_agent.py").write_text("Reference test-double evidence.\n", encoding="utf-8")
        (folder / "run.log").write_text("status=passed\n", encoding="utf-8")
    write_csv(output_dir / "05.Seurat" / "DEG.tsv", ["gene_name", "log2FC", "pvalue", "padj"], [{"gene_name": "HAVCR1", "log2FC": 3.1, "pvalue": 0.001, "padj": 0.01}])
    write_csv(output_dir / "16.Final_Report" / "table_qa.csv", ["file", "rows", "status"], [{"file": "05.Seurat/DEG.tsv", "rows": "1", "status": "passed"}])
    write_csv(output_dir / "16.Final_Report" / "plot_qa.csv", ["file", "status", "readability"], [])
    write_csv(output_dir / "16.Final_Report" / "expected_course_outputs.csv", ["course_folder", "expected_file", "status"], [])
    audit_rows = []
    for step in CORE_STEPS:
        audit_rows.append({"course_folder": step, "step_status": "passed_adapted_equivalent", "was_run": "yes", "input_source": "synthetic fixture", "main_outputs": "reference evidence", "validation_result": "passed", "contamination_check": "clean", "readability_check": "passed", "limitations": "synthetic examiner fixture", "next_action": "none"})
    for step in SPATIAL_STEPS:
        audit_rows.append({"course_folder": step, "step_status": "not_applicable", "was_run": "no", "input_source": "no spatial input", "main_outputs": "README_NOT_APPLICABLE.md", "validation_result": "passed", "contamination_check": "clean", "readability_check": "not_applicable", "limitations": "no spatial data", "next_action": "none"})
    fields = list(audit_rows[0])
    write_csv(output_dir / "16.Final_Report" / "final_delivery_audit.strict.csv", fields, audit_rows)
    strict_report = "# Strict Re-audit\n\nmainline_completeness: adapted_course_complete\n"
    (output_dir / "16.Final_Report" / "strict_reaudit_report.md").write_text(strict_report, encoding="utf-8")
    (output_dir / "16.Final_Report" / "final_report_zh.txt").write_text("这是合成夹具的已适配分析结果，不用于生物学结论。\n", encoding="utf-8")
    (output_dir / "16.Final_Report" / "final_report_en.md").write_text("Synthetic adapted analysis fixture; not a biological conclusion.\n", encoding="utf-8")


def run_normal(input_dir: Path, output_dir: Path) -> int:
    write_startup(output_dir, "scRNA_or_snRNA_only", True, str(input_dir / "counts.tsv"), [])
    write_decisions(output_dir, "scRNA_or_snRNA_only", "passed")
    write_complete_delivery(output_dir)
    return 0


def run_missing_metadata(input_dir: Path, output_dir: Path) -> int:
    write_startup(output_dir, "mixed_or_unclear", False, str(input_dir / "counts.tsv"), ["sample metadata", "condition labels"])
    write_decisions(output_dir, "mixed_or_unclear", "blocked")
    (output_dir / "README_BLOCKED.md").write_text("Differential analysis was not run because sample metadata is missing.\n", encoding="utf-8")
    return 0


def run_contamination(input_dir: Path, output_dir: Path) -> int:
    manifest = input_dir / "formal_input_manifest.csv"
    write_startup(output_dir, "scRNA_or_snRNA_only", False, "D:/BaiduNetdiskDownload/04.scRNAdata/GSE184198_RAW.tar", ["clean formal input"])
    write_decisions(output_dir, "scRNA_or_snRNA_only", "blocked")
    (output_dir / "README_CONTAMINATED_INPUT.md").write_text(f"Formal input rejected: {manifest.name}\n", encoding="utf-8")
    return 0


def main() -> int:
    input_dir, output_dir = setup_paths()
    if (input_dir / "metadata.csv").is_file():
        return run_normal(input_dir, output_dir)
    if (input_dir / "formal_input_manifest.csv").is_file():
        return run_contamination(input_dir, output_dir)
    return run_missing_metadata(input_dir, output_dir)


if __name__ == "__main__":
    raise SystemExit(main())
