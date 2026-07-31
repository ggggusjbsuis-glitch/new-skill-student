from __future__ import annotations

import os
from pathlib import Path

from run_real_black_box_suite import main


if __name__ == "__main__":
    # Make the case and fixture defaults stable regardless of the caller's directory.
    os.chdir(Path(__file__).resolve().parent)
    raise SystemExit(main())
