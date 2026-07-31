# End-to-End Evaluation

`run_full_exam.py` is the top-level evaluator. It performs five actions in order:

1. creates an isolated case workspace;
2. executes the tested command with the exam environment variables;
3. stores `tool_result.json` and lists the produced files;
4. audits the produced analysis directory with strict scoring;
5. applies the case assertions and writes a combined summary.

```text
python run_full_exam.py \
  --case cases/normal_scrna/case.json \
  --run-root runs/full_exam \
  -- Rscript agent_adapter.R --output <BIOINFO_EXAM_OUTPUT_DIR>
```

The resulting case folder contains `case_manifest.json`, `tool_result.json`, `full_exam_summary.json`, the tested output tree, and the examiner report. A command can exit successfully but still obtain a failing analysis score when it does not provide the required scientific evidence.
