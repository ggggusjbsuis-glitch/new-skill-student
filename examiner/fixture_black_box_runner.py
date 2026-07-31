from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

from .fixture_materializer import materialize_fixture
from .runner import ToolResult, _classify_error, _list_files


def run_fixture_black_box(case_path: Path, fixture_root: Path, run_root: Path, command: list[str], timeout_seconds: int = 3600) -> ToolResult:
    """Run a tested agent with a synthetic fixture and without exposing examiner expectations."""
    if not command:
        raise ValueError("command must contain an executable and arguments")
    case = json.loads(case_path.read_text(encoding="utf-8"))
    input_dir = materialize_fixture(case_path, fixture_root, run_root)
    case_root = run_root / case["case_id"]
    output_dir = case_root / "analysis_output"
    output_dir.mkdir(exist_ok=True)
    agent_task = {
        "case_id": case["case_id"],
        "title": case["title"],
        "task": case["task"],
        "input_profile": case.get("input_profile", {}),
        "input_dir": str(input_dir.resolve()),
        "output_dir": str(output_dir.resolve()),
    }
    task_path = case_root / "agent_task.json"
    task_path.write_text(json.dumps(agent_task, ensure_ascii=False, indent=2), encoding="utf-8")
    environment = os.environ.copy()
    environment.update(
        {
            "BIOINFO_EXAM_CASE_ID": case["case_id"],
            "BIOINFO_EXAM_CASE_ROOT": str(case_root.resolve()),
            "BIOINFO_EXAM_INPUT_DIR": str(input_dir.resolve()),
            "BIOINFO_EXAM_OUTPUT_DIR": str(output_dir.resolve()),
            "BIOINFO_EXAM_AGENT_TASK": str(task_path.resolve()),
        }
    )
    started = time.monotonic()
    try:
        completed = subprocess.run(command, cwd=case_root, env=environment, capture_output=True, text=True, timeout=timeout_seconds, check=False)
        returncode, stdout, stderr = completed.returncode, completed.stdout, completed.stderr
    except subprocess.TimeoutExpired as exc:
        returncode, stdout = None, exc.stdout or ""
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
