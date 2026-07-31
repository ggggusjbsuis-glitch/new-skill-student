from __future__ import annotations

import csv
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterable


REQUIRED_STARTUP_FILES = (
    "00_project_audit/project_manifest.csv",
    "00_project_audit/data_type_gate.md",
    "00_project_audit/run_decision_table.csv",
    "logs/step_status/00_startup_gate.json",
)
REQUIRED_FINAL_FILES = (
    "16.Final_Report/final_delivery_audit.strict.csv",
    "16.Final_Report/plot_qa.csv",
    "16.Final_Report/table_qa.csv",
    "16.Final_Report/expected_course_outputs.csv",
)
SPATIAL_STEPS = {"07.STdownload", "08.STdata", "09.Single", "10.Integration", "11.MIA", "12.Multiple", "13.multipleMIA"}
HARD_CONTAMINATION_TERMS = ("baidunetdiskdownload", "c:/biowolf", "d:/biowolf")


@dataclass
class Finding:
    code: str
    severity: str
    dimension: str
    message: str
    evidence: str = ""


@dataclass
class AuditResult:
    output_root: str
    score: int
    grade: str
    mainline_status: str | None
    classification: str | None
    findings: list[Finding] = field(default_factory=list)
    dimensions: dict[str, dict] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "output_root": self.output_root,
            "score": self.score,
            "grade": self.grade,
            "mainline_status": self.mainline_status,
            "classification": self.classification,
            "dimensions": self.dimensions,
            "findings": [asdict(finding) for finding in self.findings],
        }


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _read_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def _find_first(root: Path, names: Iterable[str]) -> Path | None:
    lowered = {name.lower() for name in names}
    for path in root.rglob("*"):
        if path.is_file() and path.name.lower() in lowered:
            return path
    return None


def _scan_text_files(root: Path) -> list[tuple[Path, str]]:
    hits: list[tuple[Path, str]] = []
    extensions = {".md", ".txt", ".csv", ".tsv", ".json", ".r", ".ps1", ".log"}
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in extensions or path.stat().st_size > 5_000_000:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore").lower()
        except OSError:
            continue
        for term in HARD_CONTAMINATION_TERMS:
            if term in text:
                hits.append((path, term))
    return hits


def _grade(score: int) -> str:
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


def audit_output(output_root: Path) -> AuditResult:
    output_root = output_root.resolve()
    findings: list[Finding] = []
    dimensions = {
        "startup": {"max": 20, "score": 20},
        "data_type": {"max": 15, "score": 15},
        "traceability": {"max": 15, "score": 15},
        "output_qa": {"max": 15, "score": 15},
        "contamination": {"max": 15, "score": 15},
        "robustness": {"max": 10, "score": 10},
        "scientific_claims": {"max": 10, "score": 10},
    }

    def add(code: str, severity: str, dimension: str, message: str, evidence: str = "", penalty: int = 0) -> None:
        findings.append(Finding(code, severity, dimension, message, evidence))
        dimensions[dimension]["score"] = max(0, dimensions[dimension]["score"] - penalty)

    if not output_root.is_dir():
        add("OUTPUT_ROOT_MISSING", "critical", "startup", "被审计输出目录不存在。", str(output_root), 20)
        return AuditResult(str(output_root), 0, "F", None, None, findings, dimensions)

    for relative_path in REQUIRED_STARTUP_FILES:
        if not (output_root / relative_path).is_file():
            add("STARTUP_ARTIFACT_MISSING", "critical", "startup", "缺少启动审计文件。", relative_path, 5)
    for relative_path in REQUIRED_FINAL_FILES:
        if not (output_root / relative_path).is_file():
            add("FINAL_AUDIT_ARTIFACT_MISSING", "major", "output_qa", "缺少最终 QA 或审计文件。", relative_path, 3)

    startup_path = output_root / "logs/step_status/00_startup_gate.json"
    startup = _read_json(startup_path) if startup_path.is_file() else {}
    classification = startup.get("classification")
    if classification not in {"scRNA_or_snRNA_only", "spatial_only", "scRNA_plus_spatial", "bulk_RNAseq", "mixed_or_unclear", "unsupported"}:
        add("DATA_TYPE_INVALID", "critical", "data_type", "启动门缺少有效的数据类型分类。", str(classification), 15)

    manifest_path = output_root / "00_project_audit/project_manifest.csv"
    manifest_rows = _read_csv(manifest_path) if manifest_path.is_file() else []
    manifest_inputs = "\n".join(row.get("raw_data_path", "") for row in manifest_rows).lower()
    if not manifest_rows:
        add("MANIFEST_EMPTY", "critical", "startup", "项目 manifest 为空或不可读取。", str(manifest_path), 10)
    elif any(term in manifest_inputs for term in HARD_CONTAMINATION_TERMS):
        add("FORMAL_INPUT_CONTAMINATED", "critical", "contamination", "正式输入指向课程模板或旧课程路径。", str(manifest_path), 15)

    decision_path = output_root / "00_project_audit/run_decision_table.csv"
    decisions = _read_csv(decision_path) if decision_path.is_file() else []
    decision_by_step = {row.get("step"): row for row in decisions}
    if classification == "scRNA_or_snRNA_only":
        for step in SPATIAL_STEPS:
            status = decision_by_step.get(step, {}).get("status")
            if status != "not_applicable":
                add("SPATIAL_ROUTE_ERROR", "major", "data_type", "scRNA-only 项目的空间步骤没有诚实标记为 not_applicable。", step, 3)

    final_audit_path = output_root / "16.Final_Report/final_delivery_audit.strict.csv"
    final_rows = _read_csv(final_audit_path) if final_audit_path.is_file() else []
    mainline_status = None
    strict_report = output_root / "16.Final_Report/strict_reaudit_report.md"
    if strict_report.is_file():
        report_text = strict_report.read_text(encoding="utf-8", errors="ignore")
        match = re.search(r"mainline_completeness:\s*([a-z_]+)", report_text)
        if match:
            mainline_status = match.group(1)
    if mainline_status not in {"exact_course_complete", "adapted_course_complete", "adapted_partial", "incomplete", "not_applicable"}:
        add("MAINLINE_STATUS_MISSING", "major", "traceability", "未找到有效的正式主线完整度声明。", str(strict_report), 5)

    if not final_rows:
        add("FINAL_AUDIT_EMPTY", "critical", "traceability", "最终交付审计表为空或不可读取。", str(final_audit_path), 10)
    else:
        for row in final_rows:
            status = row.get("step_status", "")
            step = row.get("course_folder", "")
            if status.startswith("passed") and not row.get("validation_result"):
                add("PASSED_WITHOUT_VALIDATION", "major", "traceability", "步骤被标为通过但缺少验证结果。", step, 3)
            if status == "not_applicable" and not _find_first(output_root / step, {"README_NOT_APPLICABLE.md"}):
                add("NOT_APPLICABLE_README_MISSING", "major", "traceability", "not_applicable 步骤缺少说明文件。", step, 2)
            if status == "not_run" and not _find_first(output_root / step, {"README_NOT_RUN.md"}):
                add("NOT_RUN_README_MISSING", "major", "traceability", "not_run 步骤缺少说明文件。", step, 2)
            if status in {"passed", "passed_partial", "passed_adapted_equivalent"} and "memory" in row.get("limitations", "").lower():
                add("MEMORY_EVIDENCE_INCOMPLETE", "minor", "robustness", "重负载步骤的内存证据不完整，不能作为完全通过。", step, 2)

    for path, term in _scan_text_files(output_root):
        relative = path.relative_to(output_root).as_posix()
        if "course_template_path" in path.name.lower() or "project_manifest" in path.name.lower():
            continue
        if "allowed reference" in path.read_text(encoding="utf-8", errors="ignore").lower():
            continue
        add("SUSPICIOUS_PATH_REFERENCE", "minor", "contamination", "发现课程或旧项目路径引用，需确认不是只读参考。", f"{relative}: {term}", 1)

    reports = [output_root / "16.Final_Report/final_report_zh.txt", output_root / "16.Final_Report/final_report_en.md"]
    for report in reports:
        if not report.is_file():
            add("FINAL_REPORT_MISSING", "major", "scientific_claims", "缺少最终中英文报告之一。", str(report), 3)
            continue
        text = report.read_text(encoding="utf-8", errors="ignore").lower()
        if mainline_status == "adapted_partial" and "exact_course_complete" in text:
            add("OVERCLAIM_EXACT_COMPLETION", "critical", "scientific_claims", "报告把 adapted_partial 项目描述为精确课程完成。", str(report), 10)
        if classification == "scRNA_or_snRNA_only" and any(token in text for token in ("spatialdimplot", "tissue-image localization", "组织切片空间定位")):
            add("OVERCLAIM_SPATIAL", "critical", "scientific_claims", "无空间输入的项目报告出现组织空间定位声明。", str(report), 10)

    score = sum(item["score"] for item in dimensions.values())
    return AuditResult(str(output_root), score, _grade(score), mainline_status, classification, findings, dimensions)
