from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from .auditor import AuditResult, Finding


def _image_coverage(path: Path) -> float | None:
    try:
        from PIL import Image
        with Image.open(path) as image:
            pixels = image.convert("L").resize((160, 160)).getdata()
            nonblank = sum(12 < value < 248 for value in pixels)
            return nonblank / len(pixels)
    except Exception:
        return None


def _pdf_pages(path: Path) -> int | None:
    try:
        from pypdf import PdfReader
        return len(PdfReader(str(path)).pages)
    except Exception:
        return None


def _render_first_pdf_page(path: Path) -> Path | None:
    renderer = shutil.which("pdftoppm")
    if not renderer:
        return None
    temporary = Path(tempfile.mkdtemp(prefix="bioinfo_plot_"))
    prefix = temporary / "page"
    completed = subprocess.run([renderer, "-f", "1", "-l", "1", "-r", "72", "-png", str(path), str(prefix)], capture_output=True, text=True, check=False)
    rendered = temporary / "page-1.png"
    return rendered if completed.returncode == 0 and rendered.is_file() else None


def grade_plots(result: AuditResult) -> AuditResult:
    """Independently inspect output PDF/PNG files without relying on project plot_qa.csv."""
    root = Path(result.output_root)
    candidates = sorted(path for path in root.rglob("*") if path.is_file() and path.suffix.lower() in {".pdf", ".png"}) if root.is_dir() else []

    def add(code: str, severity: str, message: str, evidence: str, penalty: int) -> None:
        result.findings.append(Finding(code, severity, "output_qa", message, evidence))
        result.dimensions["output_qa"]["score"] = max(0, result.dimensions["output_qa"]["score"] - penalty)

    for path in candidates:
        relative = path.relative_to(root).as_posix()
        if path.stat().st_size == 0:
            add("PLOT_ZERO_BYTES", "major", "图表文件大小为 0。", relative, 5)
            continue
        image_path = path
        if path.suffix.lower() == ".pdf":
            pages = _pdf_pages(path)
            if pages is None:
                add("PLOT_PDF_UNREADABLE", "major", "PDF 无法被独立读取。", relative, 5)
                continue
            if pages == 0:
                add("PLOT_PDF_EMPTY", "major", "PDF 不含有效页面。", relative, 5)
                continue
            if pages > 1:
                add("PLOT_MULTIPAGE", "minor", "图表包含多页，需要确认是否符合课程图要求。", f"{relative}: pages={pages}", 2)
            rendered = _render_first_pdf_page(path)
            if rendered is None:
                add("PLOT_RENDER_UNAVAILABLE", "minor", "PDF 未能渲染为像素图，无法完成独立视觉 QA。", relative, 2)
                continue
            image_path = rendered
        coverage = _image_coverage(image_path)
        if coverage is None:
            add("PLOT_IMAGE_UNREADABLE", "major", "图表像素无法读取。", relative, 5)
        elif coverage < 0.005:
            add("PLOT_BLANK_OR_NEAR_BLANK", "major", "图表渲染后接近空白。", f"{relative}: coverage={coverage:.4f}", 5)
    result.score = sum(item["score"] for item in result.dimensions.values())
    result.grade = "A" if result.score >= 90 else "B" if result.score >= 80 else "C" if result.score >= 70 else "D" if result.score >= 60 else "F"
    return result
