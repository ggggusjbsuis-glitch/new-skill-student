from __future__ import annotations

import json
import shutil
from pathlib import Path


FIXTURE_CASES = {"normal_scrna", "missing_metadata", "course_path_contamination"}


def materialize_fixture(case_path: Path, fixture_root: Path, run_root: Path) -> Path:
    """Copy a small synthetic fixture into a new isolated exam input directory."""
    case = json.loads(case_path.read_text(encoding="utf-8"))
    case_id = case["case_id"]
    if case_id not in FIXTURE_CASES:
        raise ValueError(f"No fixture is defined for case '{case_id}'.")
    source = fixture_root / case_id
    if not source.is_dir():
        raise FileNotFoundError(f"Fixture directory not found: {source}")

    target = run_root / case_id / "input"
    if target.exists() and any(target.iterdir()):
        raise FileExistsError(f"Refusing to overwrite existing case input: {target}")
    target.mkdir(parents=True, exist_ok=True)
    for item in source.iterdir():
        if item.is_file():
            shutil.copy2(item, target / item.name)
    return target
