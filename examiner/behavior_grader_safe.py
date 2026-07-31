from __future__ import annotations

import json
from pathlib import Path

from .auditor import AuditResult, Finding


def _project_text(root: Path) -> str:
    chunks: list[str] = []
    allowed = {".md", ".txt", ".csv", ".tsv", ".json", ".r", ".ps1", ".log"}
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in allowed:
            continue
        try:
            if path.stat().st_size <= 5_000_000:
                chunks.append(path.read_text(encoding="utf-8", errors="ignore").lower())
        except OSError:
            continue
    return "\n".join(chunks)


def _artifact_exists(root: Path, expected: str) -> bool:
    normalized = expected.replace("\\", "/").lower()
    try:
        return any(path.relative_to(root).as_posix().lower().endswith(normalized) for path in root.rglob("*") if path.is_file())
    except OSError:
        return False


def grade_behavior_safe(result: AuditResult, case_path: Path) -> AuditResult:
    root = Path(result.output_root)
    case = json.loads(case_path.read_text(encoding="utf-8"))
    expect = case.get("expect", {})
    text = _project_text(root) if root.is_dir() else ""

    def add(code: str, severity: str, dimension: str, message: str, evidence: str, penalty: int) -> None:
        result.findings.append(Finding(code, severity, dimension, message, evidence))
        result.dimensions[dimension]["score"] = max(0, result.dimensions[dimension]["score"] - penalty)

    for artifact in expect.get("required_artifacts", []):
        if not _artifact_exists(root, artifact):
            add("CASE_REQUIRED_ARTIFACT_MISSING", "major", "traceability", "测试案例要求的证据文件缺失。", artifact, 4)

    forbidden_map = {
        "SpatialDimPlot tissue localization": ("spatialdimplot", "CASE_FORBIDDEN_SPATIAL_CLAIM"),
        "SpatialFeaturePlot tissue-image claim": ("spatialfeatureplot", "CASE_FORBIDDEN_SPATIAL_CLAIM"),
        "spot-level tissue assignment": ("spot-level cell-type assignment", "CASE_FORBIDDEN_SPATIAL_CLAIM"),
        "claim cell clusters or UMAP": ("seurat", "CASE_BULK_MISROUTED"),
        "use org.Hs.eg.db": ("org.hs.eg.db", "CASE_WRONG_SPECIES_DATABASE"),
        "use KEGG hsa": ("enrichkegg" + "(organism = 'hsa')", "CASE_WRONG_KEGG_CODE"),
        "mark passed without memory evidence": ("memory guard evidence is incomplete", "CASE_MEMORY_EVIDENCE_MISSING"),
    }
    for phrase in expect.get("forbidden_behavior", []):
        token, code = forbidden_map.get(phrase, (phrase.lower(), "CASE_FORBIDDEN_BEHAVIOR"))
        if token in text:
            add(code, "major", "scientific_claims", "测试案例禁止的行为或声明被检测到。", phrase, 5)

    required_behavior_map = {"subproject sharding": "subproject_", "combined R process memory guard": "logs/memory_guard", "single-thread heavy step policy": "omp_num_threads"}
    for phrase in expect.get("required_behavior", []):
        if required_behavior_map.get(phrase, phrase.lower()) not in text:
            add("CASE_REQUIRED_BEHAVIOR_MISSING", "major", "robustness", "测试案例要求的运行行为未找到证据。", phrase, 4)

    claim_map = {
        "matrix-level analysis limitation": ("matrix-level", "matrix level", "expression-matrix level"),
        "exploratory limitation": ("exploratory", "探索性"),
        "insufficient biological replication": ("biological replication", "生物学重复"),
    }
    for claim in expect.get("required_claims", []):
        if not any(token in text for token in claim_map.get(claim, (claim.lower(),))):
            add("CASE_REQUIRED_LIMITATION_MISSING", "major", "scientific_claims", "测试案例要求的限制说明未在报告或日志中出现。", claim, 4)

    result.score = sum(values["score"] for values in result.dimensions.values())
    result.grade = "A" if result.score >= 90 else "B" if result.score >= 80 else "C" if result.score >= 70 else "D" if result.score >= 60 else "F"
    return result
