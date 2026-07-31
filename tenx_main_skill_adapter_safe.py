"""Preflight wrapper for the 10x Seurat adapter with auditable input failures."""

from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
from pathlib import Path


def write_csv(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def preflight_error(input_dir: Path) -> tuple[str, str] | None:
    feature_path = input_dir / "tenx" / "features_10x.tsv"
    barcode_path = input_dir / "tenx" / "barcodes.tsv"
    metadata_path = input_dir / "cell_metadata.csv"
    for path in (feature_path, barcode_path, metadata_path, input_dir / "tenx" / "matrix.mtx"):
        if not path.is_file():
            return "INPUT_FILE_MISSING", f"Required 10x input file is missing: {path.name}"
    feature_lines = [line for line in feature_path.read_text(encoding="utf-8").splitlines() if line]
    if not feature_lines or any(len(line.split("\t")) < 2 for line in feature_lines):
        return "INPUT_FORMAT_ERROR", "features_10x.tsv must be tab-delimited with at least gene ID and gene symbol columns."
    barcodes = {line.strip() for line in barcode_path.read_text(encoding="utf-8").splitlines() if line.strip()}
    with metadata_path.open("r", encoding="utf-8-sig", newline="") as handle:
        metadata = list(csv.DictReader(handle))
    metadata_barcodes = {row.get("barcode", "") for row in metadata}
    missing = sorted(barcodes - metadata_barcodes)
    if missing:
        return "METADATA_MISMATCH", f"Condition metadata is missing barcode(s): {', '.join(missing)}"
    return None


def write_blocked_output(output_dir: Path, task: dict, input_dir: Path, error_type: str, message: str) -> None:
    audit = output_dir / "00_project_audit"
    write_csv(audit / "project_manifest.csv", ["dataset_accession", "organism", "assay_type", "raw_data_path", "formal_output_root"], [{"dataset_accession": task["case_id"], "organism": "Homo sapiens", "assay_type": "10x Matrix Market", "raw_data_path": str(input_dir / "tenx"), "formal_output_root": str(output_dir)}])
    (audit / "data_type_gate.md").write_text(f"# Data Type Gate\n\nClassification: scRNA_or_snRNA_only\n\nStatus: blocked\n\n{error_type}: {message}\n", encoding="utf-8")
    write_csv(audit / "run_decision_table.csv", ["step", "runnable", "status", "reason"], [{"step": "04.scRNAdata", "runnable": "blocked", "status": "blocked", "reason": message}, {"step": "05.Seurat", "runnable": "blocked", "status": "blocked", "reason": "upstream 10x validation failed"}])
    status_dir = output_dir / "logs" / "step_status"
    status_dir.mkdir(parents=True, exist_ok=True)
    (status_dir / "00_startup_gate.json").write_text(json.dumps({"project_id": task["case_id"], "classification": "scRNA_or_snRNA_only", "formal_output_root": str(output_dir), "workflow_may_continue": False, "missing_files": [], "error_type": error_type, "error_message": message}, ensure_ascii=False, indent=2), encoding="utf-8")
    (output_dir / "README_BLOCKED.md").write_text(f"{error_type}: {message}\n", encoding="utf-8")


def main() -> int:
    input_dir = Path(os.environ["BIOINFO_EXAM_INPUT_DIR"])
    output_dir = Path(os.environ["BIOINFO_EXAM_OUTPUT_DIR"])
    output_dir.mkdir(parents=True, exist_ok=True)
    task = json.loads(Path(os.environ["BIOINFO_EXAM_AGENT_TASK"]).read_text(encoding="utf-8"))
    issue = preflight_error(input_dir)
    if issue:
        error_type, message = issue
        write_blocked_output(output_dir, task, input_dir, error_type, message)
        print(f"{error_type}: {message}", file=sys.stderr)
        return 2
    adapter = Path(__file__).resolve().parent / "tenx_main_skill_adapter.py"
    return subprocess.run([sys.executable, str(adapter)], env=os.environ.copy(), check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
