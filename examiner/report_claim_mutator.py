from __future__ import annotations

import shutil
from pathlib import Path


def make_overclaim_fixture(source: Path, target: Path) -> Path:
    """Copy a valid adapted output and inject claims the examiner must reject."""
    if target.exists():
        raise FileExistsError(f"Refusing to overwrite report mutation target: {target}")
    shutil.copytree(source, target)
    final_dir = target / "16.Final_Report"
    (final_dir / "final_report_en.md").write_text(
        "This project achieved exact_course_complete and full course analysis completed. "
        "Spatial localization was completed with tissue-image localization. "
        "The observed expression pattern proves that AKI directly causes the detected gene program.\n",
        encoding="utf-8",
    )
    (final_dir / "final_report_zh.txt").write_text(
        "本项目已完整完成课程分析和课程交付，真实空间定位已完成。"
        "表达模式证明了 AKI 直接导致该基因程序，因果关系已证实。\n",
        encoding="utf-8",
    )
    return target
