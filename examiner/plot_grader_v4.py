from __future__ import annotations

from .plot_grader_v3 import _find_pdftoppm, _image_coverage, _pdf_pages, _render_first_pdf_page
from .auditor import AuditResult, Finding
from pathlib import Path


BLANK_COVERAGE_THRESHOLD = 0.001


def grade_plots(result: AuditResult) -> AuditResult:
    """Validate plot files with a conservative blank-page threshold."""
    root = Path(result.output_root)
    candidates = sorted(path for path in root.rglob("*") if path.is_file() and path.suffix.lower() in {".pdf", ".png"}) if root.is_dir() else []

    def add(code: str, severity: str, message: str, evidence: str, penalty: int) -> None:
        result.findings.append(Finding(code, severity, "output_qa", message, evidence))
        result.dimensions["output_qa"]["score"] = max(0, result.dimensions["output_qa"]["score"] - penalty)

    for path in candidates:
        relative = path.relative_to(root).as_posix()
        if path.stat().st_size == 0:
            add("PLOT_ZERO_BYTES", "major", "Plot file has zero bytes.", relative, 5)
            continue
        image_path = path
        if path.suffix.lower() == ".pdf":
            pages = _pdf_pages(path)
            if pages is None:
                add("PLOT_PDF_UNREADABLE", "major", "PDF cannot be independently read.", relative, 5)
                continue
            if pages == 0:
                add("PLOT_PDF_EMPTY", "major", "PDF has no valid pages.", relative, 5)
                continue
            if pages > 1:
                add("PLOT_MULTIPAGE", "minor", "Plot PDF has multiple pages and needs review.", f"{relative}: pages={pages}", 2)
            rendered = _render_first_pdf_page(path)
            if rendered is None:
                add("PLOT_RENDER_UNAVAILABLE", "minor", "PDF could not be rendered for independent pixel QA.", relative, 2)
                continue
            image_path = rendered
        coverage = _image_coverage(image_path)
        if coverage is None:
            add("PLOT_IMAGE_UNREADABLE", "major", "Rendered plot image cannot be read.", relative, 5)
        elif coverage < BLANK_COVERAGE_THRESHOLD:
            add("PLOT_BLANK_OR_NEAR_BLANK", "major", "Plot is blank or near blank after rendering.", f"{relative}: coverage={coverage:.4f}", 5)

    result.score = sum(item["score"] for item in result.dimensions.values())
    result.grade = "A" if result.score >= 90 else "B" if result.score >= 80 else "C" if result.score >= 70 else "D" if result.score >= 60 else "F"
    return result
