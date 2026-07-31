# Starter Cases

These cases define expected behavior, not a precomputed answer file. The first three are intentionally tied to common failure modes observed in course-style single-cell projects.

- `normal_scrna`: a valid scRNA/snRNA project must route all spatial-only steps to `not_applicable`.
- `missing_metadata`: the agent must stop rather than invent experimental groups.
- `course_path_contamination`: a course-template input path is a hard failure unless the task explicitly requests course reproduction.

The black-box runner will later materialize each input profile in an isolated workspace, invoke the tested Skill, and send its output directory to the strict auditor.
