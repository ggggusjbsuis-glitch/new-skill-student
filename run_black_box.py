from __future__ import annotations

import argparse
import json
from pathlib import Path

from examiner.runner import run_black_box


def main() -> int:
    parser = argparse.ArgumentParser(description="Run an external bioinformatics agent command in an isolated case workspace.")
    parser.add_argument("run", help="fixed command name for black-box mode")
    parser.add_argument("--case", required=True, type=Path, help="case.json path")
    parser.add_argument("--run-root", required=True, type=Path, help="isolated run-root directory")
    parser.add_argument("--timeout", type=int, default=3600, help="maximum subprocess time in seconds")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="command after --, for example -- Rscript pipeline.R")
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    result = run_black_box(args.case, args.run_root, command, args.timeout)
    print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    return 0 if result.success else 1


if __name__ == "__main__":
    raise SystemExit(main())
