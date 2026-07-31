from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

from .runner import ToolResult, _classify_error, _list_files, materialize_case


def run_black_box_case(case_path: Path, run_root: Path, command: list[str], timeout_seconds: int = 3600) -> ToolResult:
    """Run one agent command with explicit isolated-workspace environment variables."""
    if not command:
        raise ValueError("command must contain an executable and arguments")
    case, case_root, output_dir = materialize_case(case_path, run_root)
    manifest_path = case_root / "case_manifest.json"
    environment = os.environ.copy()
    environment.update(
        {
            "BIOINFO_EXAM_CASE_ID": case["case_id"],
            "BIOINFO_EXAM_CASE_ROOT": str(case_root.resolve()),
            "BIOINFO_EXAM_OUTPUT_DIR": str(output_dir.resolve()),
            "BIOINFO_EXAM_CASE_MANIFEST": str(manifest_path.resolve()),
        }
    )
    started = time.monotonic()
    try:
        completed = subprocess.run(
            command,
            cwd=case_root,
            env=environment,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
        returncode, stdout, stderr = completed.returncode, completed.stdout, completed.stderr
    except subprocess.TimeoutExpired as exc:
        returncode = None
        stdout = exc.stdout or ""
        stderr = (exc.stderr or "") + f"\nTimed out after {timeout_seconds} seconds."

    result = ToolResult(
        case_id=case["case_id"],
        tool_name=Path(command[0]).name,
        success=returncode == 0,
        returncode=returncode,
        stdout=stdout,
        stderr=stderr,
        output_dir=str(output_dir),
        output_files=_list_files(output_dir),
        error_type=_classify_error(returncode, stderr),
        execution_time=round(time.monotonic() - started, 3),
    )
    (case_root / "tool_result.json").write_text(json.dumps(result.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return result
