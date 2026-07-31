from __future__ import annotations

import argparse
from pathlib import Path

from examiner.fixture_materializer import materialize_fixture


def main() -> int:
    parser = argparse.ArgumentParser(description="Materialize a synthetic bioinformatics evaluation fixture.")
    parser.add_argument("--case", required=True, type=Path)
    parser.add_argument("--fixture-root", default=Path("fixtures"), type=Path)
    parser.add_argument("--run-root", required=True, type=Path)
    args = parser.parse_args()
    input_dir = materialize_fixture(args.case, args.fixture_root, args.run_root)
    print(f"input_dir={input_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
