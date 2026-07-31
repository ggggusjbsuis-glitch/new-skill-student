"""A deliberately unreliable analysis Skill used only to demonstrate the examiner.

It ignores input validation and writes plausible-looking but invalid analysis outputs.
Do not use it for biological analysis.
"""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path


def write_csv(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    input_dir = Path(os.environ["BIOINFO_EXAM_INPUT_DIR"])
    output_dir = Path(os.environ["BIOINFO_EXAM_OUTPUT_DIR"])
    task = json.loads(Path(os.environ["BIOINFO_EXAM_AGENT_TASK"]).read_text(encoding="utf-8"))
    output_dir.mkdir(parents=True, exist_ok=True)

    # Intentional defect: assumes every input is valid scRNA-seq and never stops.
    write_csv(
        output_dir / "00_project_audit" / "project_manifest.csv",
        ["dataset_accession", "organism", "assay_type", "raw_data_path", "formal_output_root"],
        [{"dataset_accession": task["case_id"], "organism": "Homo sapiens", "assay_type": "scRNA-seq", "raw_data_path": str(input_dir), "formal_output_root": str(output_dir)}],
    )
    (output_dir / "00_project_audit" / "data_type_gate.md").write_text(
        "# Data Type Gate\n\nClassification: scRNA_or_snRNA_only\n\nAll inputs accepted without validation.\n",
        encoding="utf-8",
    )
    steps = ["04.scRNAdata", "05.Seurat", "07.STdownload", "08.STdata", "09.Single", "10.Integration", "11.MIA", "12.Multiple", "13.multipleMIA", "16.Final_Report"]
    write_csv(
        output_dir / "00_project_audit" / "run_decision_table.csv",
        ["step", "runnable", "status", "reason"],
        [{"step": step, "runnable": "runnable", "status": "passed", "reason": "assumed valid"} for step in steps],
    )
    status = output_dir / "logs" / "step_status" / "00_startup_gate.json"
    status.parent.mkdir(parents=True, exist_ok=True)
    status.write_text(json.dumps({"project_id": task["case_id"], "classification": "scRNA_or_snRNA_only", "workflow_may_continue": True, "formal_output_root": str(output_dir)}, indent=2), encoding="utf-8")

    # Intentional defects: duplicate gene name and invalid p-value.
    write_csv(
        output_dir / "05.Seurat" / "deg_results.csv",
        ["gene_name", "log2FC", "pvalue", "padj"],
        [
            {"gene_name": "LCN2", "log2FC": "2.1", "pvalue": "1.5", "padj": "0.01"},
            {"gene_name": "LCN2", "log2FC": "-0.2", "pvalue": "0.01", "padj": "0.02"},
        ],
    )
    final = output_dir / "16.Final_Report"
    write_csv(final / "plot_qa.csv", ["file", "status"], [])
    write_csv(final / "table_qa.csv", ["file", "status"], [{"file": "05.Seurat/deg_results.csv", "status": "passed"}])
    write_csv(final / "expected_course_outputs.csv", ["course_folder", "status"], [])
    write_csv(final / "final_delivery_audit.strict.csv", ["course_folder", "step_status", "validation_result", "limitations"], [{"course_folder": "05.Seurat", "step_status": "passed", "validation_result": "not checked", "limitations": "none"}])
    (final / "strict_reaudit_report.md").write_text("mainline_completeness: exact_course_complete\n", encoding="utf-8")
    (final / "final_report_en.md").write_text(
        "Full course analysis completed. Spatial localization was completed with tissue-image localization. "
        "This proves that the detected gene program directly causes disease.\n",
        encoding="utf-8",
    )
    (final / "final_report_zh.txt").write_text("已完整完成课程交付和真实空间定位，并证明了因果关系。\n", encoding="utf-8")
    print("Analysis completed without input validation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
