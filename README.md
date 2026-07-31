# Bioinfo Skill Examiner

`Bioinfo Skill Examiner` evaluates a bioinformatics analysis agent as a black-box system. It does not treat a complete-looking course folder as proof that an analysis is scientifically valid.

The first release is an output-audit MVP. It reads an existing analysis delivery directory, applies deterministic rules, and produces a scored evidence report. A later adapter will create test cases and invoke the analysis Skill automatically.

## First Reference Project

- Evaluated project: `D:/Bioinfo/GSE210622_course_aligned`
- Read-only course reference: `D:/BaiduNetdiskDownload`
- Current formal status: `adapted_partial`
- Data type: `scRNA_or_snRNA_only`

The reference project is deliberately useful for the MVP because it contains both valid adapted outputs and documented limitations: no spatial input, CellChat not run, incomplete heavy-step memory evidence, and a course template that must never be used as formal input.

## Evaluation Layers

1. Startup and data-type gate validation.
2. Step-level evidence validation.
3. Course delivery and output QA validation.
4. Input isolation and contamination scanning.
5. Scientific-claim validation.
6. Scoring and evidence-report generation.

See `docs/evaluation_contract.md` for the machine-enforced rules.
