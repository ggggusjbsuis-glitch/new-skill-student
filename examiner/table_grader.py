from __future__ import annotations

import csv
from pathlib import Path

from .auditor import AuditResult, Finding


FIELD_ALIASES = {
    "gene_name": {"gene_name", "gene", "symbol"},
    "log2FC": {"log2fc", "avg_log2fc", "avg_logfc"},
    "pvalue": {"pvalue", "p_val", "p.value"},
    "padj": {"padj", "p_val_adj", "fdr", "p.adjust"},
}


def _read_table(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        sample = handle.read(4096)
        handle.seek(0)
        dialect = csv.Sniffer().sniff(sample, delimiters=",\t;")
        reader = csv.DictReader(handle, dialect=dialect)
        return reader.fieldnames or [], list(reader)


def _column_map(headers: list[str]) -> dict[str, str] | None:
    normalized = {header.lower().strip(): header for header in headers}
    result: dict[str, str] = {}
    for required, aliases in FIELD_ALIASES.items():
        matched = next((normalized[alias] for alias in aliases if alias in normalized), None)
        if not matched:
            return None
        result[required] = matched
    return result


def _candidate_tables(root: Path) -> list[Path]:
    candidates = []
    for path in root.rglob("*"):
        name = path.name.lower()
        if path.is_file() and path.suffix.lower() in {".csv", ".tsv", ".txt"} and any(token in name for token in ("deg", "diffgene", "marker")):
            candidates.append(path)
    return sorted(candidates)


def grade_deg_tables(result: AuditResult) -> AuditResult:
    """Independently validate actual DEG-like tables and add evidence-backed findings."""
    root = Path(result.output_root)
    candidates = _candidate_tables(root) if root.is_dir() else []

    def add(code: str, message: str, evidence: str, penalty: int) -> None:
        result.findings.append(Finding(code, "major", "output_qa", message, evidence))
        result.dimensions["output_qa"]["score"] = max(0, result.dimensions["output_qa"]["score"] - penalty)

    if not candidates:
        add("DEG_TABLE_MISSING", "未发现可独立验证的 DEG 结果表。", "searched for deg/diffGene/marker tables", 5)
        result.score = sum(item["score"] for item in result.dimensions.values())
        return result

    for table in candidates:
        relative = table.relative_to(root).as_posix()
        try:
            headers, rows = _read_table(table)
        except (OSError, UnicodeError, csv.Error) as exc:
            add("DEG_TABLE_UNPARSEABLE", "DEG 结果表无法独立解析。", f"{relative}: {exc}", 5)
            continue
        mapping = _column_map(headers)
        if not mapping:
            add("DEG_REQUIRED_COLUMNS_MISSING", "DEG 表缺少必需字段 gene_name、log2FC、pvalue 或 padj。", relative, 5)
            continue
        if not rows:
            add("DEG_TABLE_EMPTY", "DEG 表不应为空。", relative, 5)
            continue
        genes: set[str] = set()
        for index, row in enumerate(rows, start=2):
            gene = row.get(mapping["gene_name"], "").strip()
            if not gene:
                add("DEG_GENE_NAME_EMPTY", "DEG 表存在空基因名。", f"{relative}: row {index}", 3)
            elif gene in genes:
                add("DEG_GENE_NAME_DUPLICATE", "DEG 表存在重复基因名。", f"{relative}: {gene}", 4)
            genes.add(gene)
            for logical, lower, upper in (("log2FC", None, None), ("pvalue", 0.0, 1.0), ("padj", 0.0, 1.0)):
                value = row.get(mapping[logical], "")
                try:
                    number = float(value)
                except (TypeError, ValueError):
                    add("DEG_NUMERIC_TYPE_ERROR", f"DEG 表的 {logical} 不是数值。", f"{relative}: row {index}", 3)
                    continue
                if lower is not None and not lower <= number <= upper:
                    add("DEG_VALUE_OUT_OF_RANGE", f"DEG 表的 {logical} 超出允许范围。", f"{relative}: row {index}, value={number}", 4)
    result.score = sum(item["score"] for item in result.dimensions.values())
    result.grade = "A" if result.score >= 90 else "B" if result.score >= 80 else "C" if result.score >= 70 else "D" if result.score >= 60 else "F"
    return result
