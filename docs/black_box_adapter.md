# Black-Box Adapter Contract

The black-box adapter is deliberately independent of the current interactive Skill implementation. It only needs a command that accepts an isolated workspace and writes formal results under the case's `analysis_output` directory.

The adapter records command outcome, standard output, standard error, elapsed time, generated file list, and an automatic error class. It does not invoke a shell and does not grant a case access to the course template as formal input.

Example shape:

```text
python run_black_box.py run \
  --case cases/normal_scrna/case.json \
  --run-root runs \
  -- Rscript path/to/pipeline.R --input <isolated-input> --output <isolated-output>
```

After a tested command finishes, run `run_case_exam.py` against its `analysis_output` directory. Codex Skill automation can later implement this command adapter without changing the evaluator's scoring core.
