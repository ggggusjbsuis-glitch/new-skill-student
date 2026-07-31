from __future__ import annotations

import json
import subprocess
import time
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class ToolResult:
    case_id: str
    tool_name: str
    success: bool
    returncode: int | None
    stdout: str
    stderr: str
    output_dir: str
    output_files: list[str]
    error_type: str | None
    execution_time: float

    def to_dict(self) -> dict:
        return asdict(self)


def _classify_error(returncode: int | None, stderr: str) -> str | None:
    message = stderr.lower()
    if returncode == 0:
        return None
    if "no such file" in message or "cannot find" in message or "not found" in message:
        return "INPUT_FILE_MISSING"
    if "command not found" in message or "not recognized" in message:
        return "TOOL_NOT_INSTALLED"
    if "out of memory" in message or "cannot allocate" in message:
        return "MEMORY_LIMIT"
    if "permission denied" in message or "access is denied" in message:
        return "PERMISSION_ERROR"
    return "RUNTIME_ERROR"


def _list_files(root: Path) -> list[str]:
    if not root.exists():
        return []
    return sorted(path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file())


def materialize_case(case_path: Path, run_root: Path) -> tuple[dict, Path, Path]:
    """Create isolated case metadata; raw biology input remains caller-controlled."""
    case = json.loads(case_path.read_text(encoding="utf-8"))
    case_root = run_root / case["case_id"]
    output_dir = case_root / "analysis_output"
    case_root.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(exist_ok=True)
    (case_root / "case_manifest.json").write_text(json.dumps(case, ensure_ascii=False, indent=2), encoding="utf-8")
    return case, case_root, output_dir


def run_black_box(case_path: Path, run_root: Path, command: list[str], timeout_seconds: int = 3600) -> ToolResult:
    if not command:
        raise ValueError("command must contain an executable and arguments")
    case, case_root, output_dir = materialize_case(case_path, run_root)
    started = time.monotonic()
    try:
        completed = subprocess.run(
            command,
            cwd=case_root,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
        returncode = completed.returncode
        stdout = completed.stdout
        stderr = completed.stderr
    except subprocess.TimeoutExpired as exc:
        returncode = None
        stdout = exc.stdout or ""
        stderr = (exc.stderr or "") + f"\nTimed out after {timeout_seconds} seconds."
    elapsed = round(time.monotonic() - started, 3)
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
        execution_time=elapsed,
    )
    (case_root / "tool_result.json").write_text(json.dumps(result.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return result
