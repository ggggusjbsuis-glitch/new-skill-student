from __future__ import annotations

import argparse
import json
from pathlib import Path

from examiner.black_box_runner import run_black_box_case


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a tested analysis agent in an isolated evaluation case.")
    parser.add_argument("--case", required=True, type=Path, help="case.json path")
    parser.add_argument("--run-root", required=True, type=Path, help="isolated run-root directory")
    parser.add_argument("--timeout", type=int, default=3600, help="maximum subprocess time in seconds")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="command after --")
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    result = run_black_box_case(args.case, args.run_root, command, args.timeout)
    print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    return 0 if result.success else 1


if __name__ == "__main__":
    raise SystemExit(main())
