from __future__ import annotations

import csv
import shutil
from pathlib import Path


def make_mutated_output(source: Path, target: Path, mutation: str) -> Path:
    """Copy a validated output tree and apply one controlled DEG-table mutation."""
    if target.exists():
        raise FileExistsError(f"Refusing to overwrite mutation target: {target}")
    shutil.copytree(source, target)
    table = target / "05.Seurat" / "deg_results.csv"
    with table.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
        fields = list(rows[0])
    if mutation == "invalid_pvalue":
        rows[0]["pvalue"] = "1.5"
    elif mutation == "duplicate_gene":
        rows[1]["gene_name"] = rows[0]["gene_name"]
    else:
        raise ValueError(f"Unsupported mutation: {mutation}")
    with table.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    return target
