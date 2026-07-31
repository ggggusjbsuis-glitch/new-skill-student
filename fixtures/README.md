# Minimal Reproducible Fixtures

These fixtures are deliberately tiny and synthetic. They test input interpretation and safety behavior, not biological discovery quality.

- `normal_scrna`: valid two-condition mini count matrix plus metadata.
- `missing_metadata`: count matrix without any condition metadata.
- `course_path_contamination`: a formal-input manifest that incorrectly points into the read-only course template.

The materializer copies only the fixture matching a case into the isolated exam input directory. It never copies files from `D:/BaiduNetdiskDownload` or a formal analysis root.
