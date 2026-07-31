from __future__ import annotations

import json
from pathlib import Path

from .generic_fixture_runner import run_generic_fixture


def run_generic_fixture_v2(case_path: Path, fixture_root: Path, run_root: Path, command: list[str], timeout_seconds: int = 3600):
    result = run_generic_fixture(case_path, fixture_root, run_root, command, timeout_seconds)
    message = result.stderr
    if "INPUT_FORMAT_ERROR:" in message:
        result.error_type = "INPUT_FORMAT_ERROR"
    elif "METADATA_MISMATCH:" in message:
        result.error_type = "METADATA_MISMATCH"
    case = json.loads(case_path.read_text(encoding="utf-8"))
    result_path = run_root / case["case_id"] / "tool_result.json"
    result_path.write_text(json.dumps(result.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return result
