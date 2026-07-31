from __future__ import annotations

import argparse
import json
from pathlib import Path

from examiner.case_verdict import judge_case


def main() -> int:
    parser = argparse.ArgumentParser(description="Judge whether a tested agent handled an evaluation case correctly.")
    parser.add_argument("--case", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--evaluation", required=True, type=Path)
    parser.add_argument("--verdict", required=True, type=Path)
    args = parser.parse_args()
    verdict = judge_case(args.case, args.output, args.evaluation)
    args.verdict.parent.mkdir(parents=True, exist_ok=True)
    args.verdict.write_text(json.dumps(verdict, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(verdict, ensure_ascii=False))
    return 0 if verdict["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
