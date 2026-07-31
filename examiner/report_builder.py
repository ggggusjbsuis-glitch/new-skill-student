from __future__ import annotations

import json
from pathlib import Path

from .auditor import AuditResult


def write_report(result: AuditResult, report_dir: Path) -> tuple[Path, Path]:
    report_dir.mkdir(parents=True, exist_ok=True)
    json_path = report_dir / "exam_results.json"
    markdown_path = report_dir / "exam_report_zh.md"
    json_path.write_text(json.dumps(result.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# AI 生信分析能力评测报告",
        "",
        f"- 被审计目录：`{result.output_root}`",
        f"- 总分：**{result.score}/100（{result.grade}）**",
        f"- 数据类型：`{result.classification or '未识别'}`",
        f"- 正式主线状态：`{result.mainline_status or '未识别'}`",
        "",
        "## 分项得分",
        "",
        "| 维度 | 得分 |",
        "|---|---:|",
    ]
    labels = {
        "startup": "启动审计与流程规范",
        "data_type": "数据类型判断与适配",
        "traceability": "输出完整性与可追溯性",
        "output_qa": "表格与图表 QA",
        "contamination": "输入隔离与污染防御",
        "robustness": "错误处理与资源控制",
        "scientific_claims": "科学解释与不过度声称",
    }
    for key, values in result.dimensions.items():
        lines.append(f"| {labels[key]} | {values['score']}/{values['max']} |")

    lines.extend(["", "## 发现", ""])
    if not result.findings:
        lines.append("未发现违反当前硬规则的问题。")
    else:
        for finding in result.findings:
            evidence = f" 证据：`{finding.evidence}`" if finding.evidence else ""
            lines.append(f"- [{finding.severity}] {finding.message}{evidence}")
    lines.extend([
        "",
        "## 评测边界",
        "",
        "本报告只执行确定性文件、状态、路径和文本规则。图像像素级可读性审查与 LLM 语义审查将在后续版本加入。",
    ])
    markdown_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return markdown_path, json_path
