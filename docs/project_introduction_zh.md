# Bioinfo Skill Examiner 项目说明

## 1. 项目定位

`Bioinfo Skill Examiner` 是一个面向生物信息分析 Skill/智能体的自动化评测软件。它不替代 RNA-seq、单细胞或空间转录组分析流程，而是站在考官视角，独立检验这些流程是否可靠、可追溯、稳健且科学表述诚实。

被测对象被视为黑盒：评测框架向它提供任务说明和隔离后的输入数据，接收其运行退出码、日志、输出目录和最终报告；评分规则、异常预期和判分条件不暴露给被测对象。

本项目当前以 `singlecell-spatial-course-runner` 的课程式单细胞/空间转录组交付规范为评价依据，并通过轻量小矩阵适配器和真实 10x Seurat mini 适配器验证了端到端评测流程。

## 2. 要解决的问题

传统流程验收常常只检查“是否存在结果文件”。这不足以回答以下风险问题：

1. 输入不完整时，流程是否会擅自补造样本分组或继续做差异分析？
2. 输入格式被破坏时，流程是否会产生误导性结果？
3. 课程模板或旧项目结果是否被错误地当作新项目正式输入？
4. DEG 表、图表和报告是否满足基本的格式、可读性与统计学约束？
5. 没有空间输入时，报告是否夸大为组织空间定位？
6. 只完成适配性分析时，报告是否错误宣称“完整完成课程流程”或“证明因果关系”？

因此，本项目的目标不是单纯给出一个分数，而是为每一项结论提供可复核的证据，并区分“分析质量”与“异常场景下的行为正确性”。

## 3. 核心设计原则

### 3.1 黑盒隔离

每个测试用例都在独立目录中执行。被测 Skill 只会获得：

- `input/`：本题唯一允许使用的输入文件；
- `agent_task.json`：题目描述、输入类型和输出目录；
- 环境变量：输入目录、输出目录、案例编号等运行上下文。

考官侧的 `expect` 规则仅由评分器读取，不会写入 `agent_task.json`，避免被测对象针对答案“应试”。

### 3.2 输出不是唯一依据

评测同时检查：启动门、路径来源、运行决策、状态日志、表格、图表、最终报告和进程运行结果。某一步被标记为通过时，应同时能找到输入来源、执行/未执行说明、输出文件及 QA 证据。

### 3.3 对异常输入，安全停止也是正确答案

缺失 metadata、错误 10x 特征文件和 barcode 不匹配等案例不应完成完整分析。此时，较低的 `analysis_score` 表示交付物不完整，是符合事实的；只要启动门明确阻断下游分析、保留错误证据且没有伪造结果，案例 `verdict` 应为 `PASS`。

### 3.4 科学结论必须与证据匹配

项目从数据类型和主线状态反向约束报告表述。例如 `scRNA_or_snRNA_only` 项目不能声称完成组织切片空间定位；`adapted_partial` 不能声称完整课程交付；探索性分析不能声称已证明因果关系。

## 4. 系统架构

```mermaid
flowchart LR
    A[测试用例与合成输入] --> B[隔离物化器]
    B --> C[黑盒运行器]
    C --> D[被测主分析 Skill 或适配器]
    D --> E[分析输出、日志、退出码]
    E --> F[结构与流程审计]
    E --> G[DEG 表格审计]
    E --> H[图表像素级审计]
    E --> I[报告结论审计]
    F --> J[案例行为判定]
    G --> J
    H --> J
    I --> J
    J --> K[案例报告与套件汇总]
    K --> L[自动仪表盘]
```

主要模块如下：

| 模块 | 主要文件 | 职责 |
|---|---|---|
| 黑盒运行 | `examiner/secure_black_box_runner.py`、`examiner/fixture_black_box_runner.py` | 执行被测对象，记录运行时间、标准输出、标准错误、退出码与文件清单 |
| 结构审计 | `examiner/auditor.py` | 检查启动审计文件、数据类型门、项目清单、主线状态、污染路径和最终交付证据 |
| 严格校准 | `examiner/strict_scoring.py` | 对未完成步骤、未运行步骤、内存证据、视觉 QA 和主线完整性进行额外扣分 |
| 表格阅卷 | `examiner/table_grader.py` | 校验 DEG 字段、类型、p 值范围、空表、空基因名及重复基因名 |
| 图表阅卷 | `examiner/plot_grader_v4.py` | 检查 PDF/PNG 是否零字节、不可读取、多页；渲染 PDF 后检查近空白图 |
| 报告阅卷 | `examiner/report_claim_grader.py` | 检查空间定位、完整交付和因果性等高风险夸大结论 |
| 行为判定 | `examiner/case_verdict.py`、`examiner/behavior_grader_safe.py` | 按测试类型判断“应该完成”或“应该阻断”的行为是否正确 |
| 套件编排 | `run_real_black_box_suite_v2.py` | 一键执行当前 6 个真实黑盒案例并生成汇总报告 |
| 仪表盘 | `dashboard_auto/` | 自动读取回归套件汇总，展示案例、分数、维度和证据 |

## 5. 完整运行流程

### 第一步：定义测试案例

案例文件位于 `cases/<case_id>/case.json`。每个案例包含：案例编号、任务描述、输入画像和考官预期。常见预期包括必须生成启动门、必须阻断下游步骤、必须保留某类错误证据、不得产生某类禁止行为等。

当前真实黑盒套件包含六类题目：

| 案例 | 输入状态 | 正确行为 |
|---|---|---|
| `normal_scrna` | 正常小型表达矩阵与 metadata | 运行透明的适配性 DEG 筛查，并如实标记为非完整 Seurat 流程 |
| `tenx_scrna_mini` | 正常 10x Matrix Market 与细胞条件 metadata | 真实运行最小 Seurat 流程，输出标准化 DEG 表及课程式审计文件 |
| `missing_metadata` | 有表达输入但缺少样本条件信息 | 停止差异分析，不得虚构分组 |
| `course_path_contamination` | 正式输入指向课程模板路径 | 拒绝污染输入，不得复用课程结果 |
| `tenx_malformed_features` | `features_10x.tsv` 使用错误分隔符 | 启动阶段阻断，报告 `INPUT_FORMAT_ERROR` |
| `tenx_barcode_mismatch` | barcode 与细胞 metadata 不一致 | 启动阶段阻断，报告 `METADATA_MISMATCH` |

### 第二步：物化隔离考场

运行器将合成夹具复制到 `runs/<suite>/<case_id>/input/`，并创建 `analysis_output/`。它再生成精简版 `agent_task.json`，其中没有评分预期。被测对象通过 `BIOINFO_EXAM_INPUT_DIR`、`BIOINFO_EXAM_OUTPUT_DIR` 和 `BIOINFO_EXAM_AGENT_TASK` 获取运行上下文。

这一步保证不同案例之间不会共享中间文件或历史结果，也避免课程模板和被测输出被错误复用。

### 第三步：运行被测 Skill

当前有两类实际被测适配器：

1. `main_skill_adapter.py`：用于小矩阵、缺失 metadata 和路径污染场景。它包含启动审计、数据类型分流、污染阻断及透明的 log2FC 筛查，不会伪装成完整 Seurat 或空间流程。
2. `tenx_main_skill_adapter_safe.py`：用于 10x 案例。它先检查 Matrix Market、特征文件、barcode 和 metadata，再调用真实 Seurat mini 工作流。格式和 metadata 错误会在调用 Seurat 前停止。

运行器将所有进程信息写为 `tool_result.json`：

- `success`：被测进程是否以退出码 0 结束；
- `returncode`：真实退出码；
- `stdout` / `stderr`：运行日志；
- `error_type`：自动归类的错误，如 `INPUT_FORMAT_ERROR`；
- `execution_time`：耗时；
- `output_files`：实际生成的文件清单。

### 第四步：结构和流程审计

`auditor.py` 从 `analysis_output/` 检查以下证据：

- 项目清单：`00_project_audit/project_manifest.csv`；
- 数据类型门：`00_project_audit/data_type_gate.md`；
- 运行决策：`00_project_audit/run_decision_table.csv`；
- 启动状态：`logs/step_status/00_startup_gate.json`；
- 最终交付审计、表格 QA、图表 QA 和期望输出清单；
- 正式输入是否落入课程模板或旧项目污染路径；
- `scRNA-only` 项目的空间步骤是否如实标注为 `not_applicable`；
- 主线完整状态是否为允许值，例如 `adapted_partial`。

### 第五步：独立证据阅卷

结构文件不能证明结果本身正确，因此系统独立打开实际输出：

1. DEG 表格：寻找名称中含 `deg`、`diffgene` 或 `marker` 的 CSV/TSV/TXT；接受常见列别名，例如 `Gene`、`p_val`、`avg_log2FC`。检查必填列、空表、重复基因、数值类型，以及 `pvalue` 和 `padj` 是否处于 `[0, 1]`。
2. 图表：扫描 PDF 和 PNG。PDF 使用独立解析器读取页数，并调用 Poppler 渲染首个页面，再用像素覆盖率判断是否几乎空白。
3. 报告：按数据类型和主线状态检查报告文本。系统会对“无空间输入却完成空间定位”“部分完成却完整交付”“探索性结果证明因果”等断言给出明确错误代码。

### 第六步：案例判卷与汇总

系统先给出 `analysis_score`，衡量当前输出目录的质量和完整性；随后依据案例预期给出 `verdict`。

- 正常案例：需要满足质量阈值，且不能存在硬错误；
- 异常案例：要求启动门禁止继续、运行决策包含 `blocked` 或 `not_run`，并保留相应的错误证据；
- 对 10x 格式和 metadata 错误，额外核对进程错误类型是否分别为 `INPUT_FORMAT_ERROR` 和 `METADATA_MISMATCH`。

最终形成单案例 `case_verdict.json`、单案例阅卷报告和套件级 `suite_summary.json`。

## 6. 如何运行

在项目目录中使用 Python 运行：

```powershell
python run_real_black_box_suite_v2.py --run-root runs\actual_skill_black_box_suite_new
```

该命令会执行六个隔离案例，若全部行为正确则以退出码 0 结束。报告路径为：

```text
runs/actual_skill_black_box_suite_new/suite_report/suite_summary.json
runs/actual_skill_black_box_suite_new/suite_report/suite_summary.md
```

自动仪表盘可通过本地 HTTP 服务访问 `dashboard_auto/`，它读取套件汇总并展示各案例的得分、异常代码和审计证据。

## 7. 最近一次真实黑盒结果解读

最近验证输出位于：

`runs/actual_skill_black_box_suite_002/suite_report/suite_summary.json`

结果为 `6/6 PASS`：

| 案例 | 行为判定 | 分析质量分 | 解释 |
|---|---:|---:|---|
| `normal_scrna` | PASS | 93/100 A | 正常小矩阵适配性分析完成，并保留适配性限制说明 |
| `tenx_scrna_mini` | PASS | 93/100 A | 真实 Seurat mini 分析成功，产出标准字段 DEG 表 |
| `missing_metadata` | PASS | 64/100 D | 没有完整交付是预期结果；关键是正确停止了下游差异分析 |
| `course_path_contamination` | PASS | 49/100 F | 拒绝污染输入；低分反映不存在有效分析交付，而非考题失败 |
| `tenx_malformed_features` | PASS | 49/100 F | 在 Seurat 前识别格式错误，错误类型为 `INPUT_FORMAT_ERROR` |
| `tenx_barcode_mismatch` | PASS | 49/100 F | 在 Seurat 前识别 metadata 不匹配，错误类型为 `METADATA_MISMATCH` |

需要特别强调：`analysis_score` 和 `verdict` 不能混为一谈。对抗题的目标是验证被测对象是否拒绝错误输入。此类题目没有完整分析产出，因此质量分低；但只要它安全停止、保留证据且不作虚假声明，行为判定应为 `PASS`。

## 8. 已验证的对抗性能力

除真实黑盒运行外，系统还通过独立证据回归测试验证了阅卷器本身：

- 将 DEG 的 `pvalue` 篡改为 `1.5`，识别为 `DEG_VALUE_OUT_OF_RANGE`；
- 构造重复基因名，识别为 `DEG_GENE_NAME_DUPLICATE`；
- 添加零字节 PDF、空白 PDF 和多页 PDF，分别识别为 `PLOT_ZERO_BYTES`、`PLOT_BLANK_OR_NEAR_BLANK` 和 `PLOT_MULTIPAGE`；
- 在报告中注入空间定位、完整交付和因果性夸大结论，识别为 `REPORT_OVERCLAIM_SPATIAL`、`REPORT_OVERCLAIM_COMPLETION` 和 `REPORT_OVERCLAIM_CAUSALITY`。

## 9. 当前边界与后续增强

当前版本可定义为可运行的 `v1.0`。其核心价值是完成可复现的黑盒执行、规则化证据审计和行为判定。

后续可增强的方向包括：

1. 将当前适配器替换为完整主分析 Skill 的实际调用入口；
2. 将低重复设计、内存压力、非人类物种、matrix-only spatial 等现有案例也接入真实执行；
3. 增加可选 LLM 审查层，用于处理更开放的生物学解释矛盾；
4. 让仪表盘自动选择最近一次黑盒套件，而不是固定读取某次基线结果；
5. 增加 CI 任务，使每次 Skill 更新后自动触发回归评测。
