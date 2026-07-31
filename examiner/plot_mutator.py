from __future__ import annotations

import shutil
from pathlib import Path


def make_plot_mutation_fixture(source: Path, target: Path) -> Path:
    """Copy a validated output and add controlled invalid plot artifacts for grader tests."""
    if target.exists():
        raise FileExistsError(f"Refusing to overwrite plot mutation target: {target}")
    shutil.copytree(source, target)
    plot_dir = target / "05.Seurat"
    plot_dir.mkdir(exist_ok=True)
    (plot_dir / "zero_byte_plot.pdf").write_bytes(b"")
    from reportlab.pdfgen import canvas
    blank = canvas.Canvas(str(plot_dir / "blank_plot.pdf"))
    blank.showPage()
    blank.save()
    multipage = canvas.Canvas(str(plot_dir / "multipage_plot.pdf"))
    multipage.drawString(72, 720, "Synthetic multi-page plot test")
    multipage.showPage()
    multipage.drawString(72, 720, "Second page")
    multipage.save()
    return target
