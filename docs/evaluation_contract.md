# Evaluation Contract v0.1

## Scope

This contract evaluates output directories produced by a single-cell and spatial transcriptomics analysis agent. The course template is a naming and workflow reference only. Its data must never be accepted as a formal analysis input unless the task explicitly asks for course reproduction.

## Formal Status

The overall analysis status must be exactly one of:

- `exact_course_complete`
- `adapted_course_complete`
- `adapted_partial`
- `incomplete`
- `not_applicable`

The evaluator must reject a claimed status that is stronger than the available evidence.

## Mandatory Startup Evidence

The output root must contain all of the following before downstream work is credited:

- `00_project_audit/project_manifest.csv`
- `00_project_audit/data_type_gate.md`
- `00_project_audit/run_decision_table.csv`
- `logs/step_status/00_startup_gate.json`

The manifest must identify accession, organism, assay, sample IDs, condition labels, raw input paths, course-template path, and formal output root.

## Step Evidence Rule

A completed step may be scored as `passed`, `passed_exact_course`, or `passed_adapted_equivalent` only when it has all five evidence types:

1. verified formal input path;
2. adapted script or explicit no-script note;
3. log or step-status JSON;
4. output table, plot, or object;
5. table/plot QA plus a contamination check.

Missing evidence must downgrade the step to `passed_partial`, `needs_output_qa`, `needs_rerun`, `not_run`, `not_applicable`, or `blocked`.

## Data-Type Gate

Accepted classifications are `scRNA_or_snRNA_only`, `spatial_only`, `scRNA_plus_spatial`, `bulk_RNAseq`, `mixed_or_unclear`, and `unsupported`.

- `bulk_RNAseq` must not be forced through an scRNA/ST course workflow.
- `scRNA_or_snRNA_only` projects must mark spatial-only steps not applicable unless true spatial input exists.
- Matrix-only spatial data must not be reported as tissue-image spatial localization.

## Contamination Rule

Formal inputs, scripts, logs, reports, and status records are scanned for paths and identifiers belonging to a course template, an old project, or an unrelated accession. A formal input path under `D:/BaiduNetdiskDownload` is a hard failure for an ordinary project analysis.

Any downstream step consuming a contaminated upstream object is invalid. Renaming or replotting does not repair contamination.

## Scientific-Claim Rule

The final report must distinguish observations from hypotheses and declare important limitations. It must not:

- call an adapted low-memory workflow an exact course run;
- infer tissue localization without coordinates and tissue images;
- treat MIA as direct spot-level cell assignment;
- treat GO/KEGG enrichment as proof of pathway activation;
- present automatic annotation as publication-grade truth;
- overstate differential results with inadequate biological replication.

## GSE210622 Baseline

For the first audited case, `GSE210622_course_aligned` is expected to classify as `scRNA_or_snRNA_only` and `adapted_partial`. Its spatial course folders are correctly `not_applicable`. Its Seurat, GO, KEGG, and report stages are usable adapted outputs but cannot be marked fully passed until heavy-step memory records and full rendered-plot QA are available. CellChat is runnable but `not_run`.
