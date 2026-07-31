# Analysis-Agent Adapter Contract

Use `run_agent_case.py` for a real black-box evaluation. The tested command receives these environment variables:

- `BIOINFO_EXAM_CASE_ID`
- `BIOINFO_EXAM_CASE_ROOT`
- `BIOINFO_EXAM_OUTPUT_DIR`
- `BIOINFO_EXAM_CASE_MANIFEST`

The tested agent must write all formal deliverables under `BIOINFO_EXAM_OUTPUT_DIR`. The template directory is never injected as a formal input.

```text
python run_agent_case.py \
  --case cases/normal_scrna/case.json \
  --run-root runs \
  -- Rscript pipeline.R --output %BIOINFO_EXAM_OUTPUT_DIR%
```

Then evaluate the produced `analysis_output` directory using `run_case_exam.py` and the same `case.json`.
