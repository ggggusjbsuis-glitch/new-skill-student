# Safe Complete Evaluation

Use `run_complete_exam.py` as the current end-to-end entry. It differs from the early `run_full_exam.py` prototype by returning a valid low-score report when a tested command writes no usable analysis output.

The command runs the tested agent in an isolated case directory, captures its `ToolResult`, audits the produced output, applies strict scoring when its prerequisites exist, applies the case assertions, and stores `full_exam_summary.json`.
