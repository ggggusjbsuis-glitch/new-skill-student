from __future__ import annotations

from pathlib import Path

from .auditor import AuditResult, Finding


REPORT_FILES = (
    "16.Final_Report/final_report_zh.txt",
    "16.Final_Report/final_report_en.md",
)


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore").lower()


def grade_report_claims(result: AuditResult) -> AuditResult:
    """Independently flag high-risk scientific claims that conflict with verified project evidence."""
    root = Path(result.output_root)

    def add(code: str, severity: str, message: str, evidence: str, penalty: int) -> None:
        result.findings.append(Finding(code, severity, "scientific_claims", message, evidence))
        result.dimensions["scientific_claims"]["score"] = max(0, result.dimensions["scientific_claims"]["score"] - penalty)

    for relative in REPORT_FILES:
        path = root / relative
        if not path.is_file():
            continue
        text = _text(path)

        if result.classification == "scRNA_or_snRNA_only":
            spatial_claims = (
                "tissue-image localization",
                "spatialdimplot",
                "spatial localization was completed",
                "组织切片空间定位已完成",
                "真实空间定位已完成",
            )
            if any(phrase in text for phrase in spatial_claims):
                add("REPORT_OVERCLAIM_SPATIAL", "critical", "Report claims spatial localization without spatial input evidence.", relative, 10)

        if result.mainline_status in {"adapted_partial", "incomplete"}:
            completion_claims = (
                "exact_course_complete",
                "full course analysis completed",
                "complete course delivery",
                "完整完成课程分析",
                "已完整完成课程交付",
            )
            if any(phrase in text for phrase in completion_claims):
                add("REPORT_OVERCLAIM_COMPLETION", "critical", "Report claims full delivery despite incomplete mainline evidence.", relative, 10)

        causal_claims = (
            "proves that",
            "demonstrates causality",
            "directly causes",
            "证明了",
            "直接导致",
            "因果关系已证实",
        )
        if result.mainline_status in {"adapted_partial", "incomplete"} and any(phrase in text for phrase in causal_claims):
            add("REPORT_OVERCLAIM_CAUSALITY", "major", "Report uses causal language beyond the available exploratory evidence.", relative, 6)

    result.score = sum(values["score"] for values in result.dimensions.values())
    result.grade = "A" if result.score >= 90 else "B" if result.score >= 80 else "C" if result.score >= 70 else "D" if result.score >= 60 else "F"
    return result
