# Main Adapter Regression Runner

Run the core normal-input, missing-metadata, and course-path-contamination cases in one command:

```text
python run_main_adapter_regression.py --run-root runs/regression_001
```

The run root must be new or empty. The runner preserves every case's isolated input, tested output, ToolResult, evaluator report, behavior verdict, and a suite summary.
