# Lightweight Main Skill Adapter

`main_skill_adapter.py` is the first executable command boundary for the evaluation MVP. It accepts the exam environment variables and performs only:

- startup audit and data-type gating;
- metadata absence blocking;
- course-template path rejection;
- a transparent small count-matrix log2 fold-change screening for the normal fixture.

It labels the normal fixture as `adapted_partial`. It must not be presented as a replacement for the full single-cell and spatial transcriptomics Skill.

Use it through the existing fixture runner:

```text
python run_fixture_exam.py --case cases/normal_scrna/case.json --fixture-root fixtures --run-root runs/main_skill -- python main_skill_adapter.py
```
