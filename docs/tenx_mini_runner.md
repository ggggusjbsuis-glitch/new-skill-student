# 10x Seurat Mini Runner

This runner is a real Seurat execution smoke test for the evaluator. It reads a synthetic 10x Matrix Market bundle and explicit cell-condition metadata, then saves a normalized Seurat object and a small differential-expression screen.

```text
Rscript run_tenx_seurat_mini.R fixtures/tenx_scrna_mini output/tenx_mini
```

It is deliberately not a full production workflow: it performs no complete QC, integration, annotation, CellChat, spatial analysis, or formal enrichment.
