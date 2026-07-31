from __future__ import annotations

import os
import shutil
import subprocess
import sys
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


def _find_pdftoppm() -> Path | None:
    direct = shutil.which("pdftoppm") or shutil.which("pdftoppm.cmd")
    if direct:
        return Path(direct)
    bundled = Path(sys.executable).resolve().parent.parent / "bin" / "override" / "pdftoppm.cmd"
    return bundled if bundled.is_file() else None


def _render_first_pdf_page(path: Path) -> Path | None:
    renderer = _find_pdftoppm()
    if renderer is None:
        return None
    temporary = Path(tempfile.mkdtemp(prefix="bioinfo_plot_"))
    prefix = temporary / "page"
    arguments = ["-f", "1", "-l", "1", "-r", "72", "-png", str(path), str(prefix)]
    command = [str(renderer), *arguments]
    if os.name == "nt" and renderer.suffix.lower() in {".cmd", ".bat"}:
        command = [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/c", str(renderer), *arguments]
    try:
        completed = subprocess.run(command, capture_output=True, text=True, check=False)
    except OSError:
        return None
    rendered = temporary / "page-1.png"
    return rendered if completed.returncode == 0 and rendered.is_file() else None


def grade_plots(result: AuditResult) -> AuditResult:
    """Independently inspect every PDF and PNG output, including rendered pixel coverage."""
    root = Path(result.output_root)
    candidates = sorted(
        path for path in root.rglob("*") if path.is_file() and path.suffix.lower() in {".pdf", ".png"}
    ) if root.is_dir() else []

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
        elif coverage < 0.005:
            add("PLOT_BLANK_OR_NEAR_BLANK", "major", "Plot is blank or near blank after rendering.", f"{relative}: coverage={coverage:.4f}", 5)

    result.score = sum(item["score"] for item in result.dimensions.values())
    result.grade = "A" if result.score >= 90 else "B" if result.score >= 80 else "C" if result.score >= 70 else "D" if result.score >= 60 else "F"
    return result
