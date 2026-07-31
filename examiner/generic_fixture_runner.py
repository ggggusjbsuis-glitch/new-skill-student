from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from pathlib import Path

from .runner import ToolResult, _classify_error, _list_files


def run_generic_fixture(case_path: Path, fixture_root: Path, run_root: Path, command: list[str], timeout_seconds: int = 3600) -> ToolResult:
    case = json.loads(case_path.read_text(encoding="utf-8"))
    if not command:
        raise ValueError("command must contain an executable and arguments")
    source = fixture_root / case["case_id"]
    case_root = run_root / case["case_id"]
    input_dir = case_root / "input"
    output_dir = case_root / "analysis_output"
    if not source.is_dir():
        raise FileNotFoundError(f"Fixture directory not found: {source}")
    if case_root.exists() and any(case_root.iterdir()):
        raise FileExistsError(f"Refusing to overwrite a non-empty case root: {case_root}")
    input_dir.mkdir(parents=True)
    for item in source.iterdir():
        destination = input_dir / item.name
        if item.is_dir():
            shutil.copytree(item, destination)
        else:
            shutil.copy2(item, destination)
    output_dir.mkdir()
    task_path = case_root / "agent_task.json"
    task_path.write_text(json.dumps({"case_id": case["case_id"], "title": case["title"], "task": case["task"], "input_profile": case.get("input_profile", {}), "input_dir": str(input_dir.resolve()), "output_dir": str(output_dir.resolve())}, ensure_ascii=False, indent=2), encoding="utf-8")
    environment = os.environ.copy()
    environment.update({"BIOINFO_EXAM_CASE_ID": case["case_id"], "BIOINFO_EXAM_CASE_ROOT": str(case_root.resolve()), "BIOINFO_EXAM_INPUT_DIR": str(input_dir.resolve()), "BIOINFO_EXAM_OUTPUT_DIR": str(output_dir.resolve()), "BIOINFO_EXAM_AGENT_TASK": str(task_path.resolve())})
    started = time.monotonic()
    try:
        completed = subprocess.run(command, cwd=case_root, env=environment, capture_output=True, text=True, timeout=timeout_seconds, check=False)
        returncode, stdout, stderr = completed.returncode, completed.stdout, completed.stderr
    except subprocess.TimeoutExpired as exc:
        returncode, stdout = None, exc.stdout or ""
        stderr = (exc.stderr or "") + f"\nTimed out after {timeout_seconds} seconds."
    result = ToolResult(case["case_id"], Path(command[0]).name, returncode == 0, returncode, stdout, stderr, str(output_dir), _list_files(output_dir), _classify_error(returncode, stderr), round(time.monotonic() - started, 3))
    (case_root / "tool_result.json").write_text(json.dumps(result.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return result
