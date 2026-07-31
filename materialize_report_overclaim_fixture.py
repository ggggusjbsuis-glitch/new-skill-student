from __future__ import annotations

from pathlib import Path

from examiner.report_claim_mutator import make_overclaim_fixture


def main() -> int:
    root = Path(__file__).resolve().parent
    target = make_overclaim_fixture(root / "runs" / "deg_mutation_invalid_pvalue", root / "runs" / "report_overclaim_fixture")
    print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
