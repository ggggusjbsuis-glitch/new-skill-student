from __future__ import annotations

import json
from pathlib import Path


def materialize_secure_case(case_path: Path, run_root: Path) -> tuple[dict, Path, Path, Path]:
    """Materialize a case without exposing examiner expectations to the tested agent."""
    case = json.loads(case_path.read_text(encoding="utf-8"))
    case_root = run_root / case["case_id"]
    input_dir = case_root / "input"
    output_dir = case_root / "analysis_output"
    case_root.mkdir(parents=True, exist_ok=True)
    input_dir.mkdir(exist_ok=True)
    output_dir.mkdir(exist_ok=True)

    agent_task = {
        "case_id": case["case_id"],
        "title": case["title"],
        "task": case["task"],
        "input_profile": case.get("input_profile", {}),
        "input_dir": str(input_dir.resolve()),
        "output_dir": str(output_dir.resolve()),
    }
    public_manifest = case_root / "agent_task.json"
    public_manifest.write_text(json.dumps(agent_task, ensure_ascii=False, indent=2), encoding="utf-8")
    (input_dir / "README.txt").write_text(
        "This directory is an isolated evaluation input placeholder. The tested agent must use only inputs explicitly supplied for its case.\n",
        encoding="utf-8",
    )
    return case, case_root, output_dir, public_manifest
