# Secure Black-Box Mode

Use `run_secure_complete_exam.py` for real evaluations. The tested agent receives only `agent_task.json`, which includes the task and input profile. It never receives the case `expect` rules, required error findings, or score ceilings.

Examiner-only expectations remain in the original `cases/<case_id>/case.json` and are read only after the command has finished.
