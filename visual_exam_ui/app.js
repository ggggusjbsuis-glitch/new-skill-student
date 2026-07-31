const stages = [
  ["启动考场", "创建六个相互隔离的输入、输出与日志目录。"],
  ["正常小矩阵", "检查主分析 Skill 能否在正常输入下完成适配性分析。"],
  ["正常 10x Seurat", "运行真实 10x mini Seurat 流程并审计结果。"],
  ["异常输入阻断", "检查缺失 metadata、格式损坏与 barcode 不匹配是否被安全停止。"],
  ["污染与证据审计", "检查课程路径污染、DEG 表、图表及结论表述。"],
  ["最终评审", "汇总行为判定、分析质量和全部证据。"]
];
let startedAt = 0; let state = null;

function renderStages(index) {
  document.querySelector("#stage-list").innerHTML = stages.map((stage, i) => `<li class="${i < index ? "done" : i === index ? "active" : ""}">${i + 1}. ${stage[0]}</li>`).join("");
  const current = stages[Math.min(index, stages.length - 1)];
  document.querySelector("#stage-title").textContent = current[0];
  document.querySelector("#stage-note").textContent = current[1];
}

function displayResults(summary) {
  document.querySelector("#running-view").hidden = true;
  document.querySelector("#result-view").hidden = false;
  const allPass = summary.failed === 0;
  document.querySelector("#status-line").textContent = allPass ? "黑盒评测完成，所有案例行为正确。" : "黑盒评测完成，存在未通过案例。";
  document.querySelector("#result-title").textContent = allPass ? "最终评审：通过" : "最终评审：未通过";
  document.querySelector("#result-score").textContent = `${summary.passed}/${summary.total}`;
  document.querySelector("#result-summary").innerHTML = `<div><span>总案例</span><b>${summary.total}</b></div><div><span>通过</span><b>${summary.passed}</b></div><div><span>失败</span><b>${summary.failed}</b></div>`;
  document.querySelector("#result-cases").innerHTML = summary.cases.map(item => `<div class="case"><b>${item.case_id}</b><span class="${item.verdict === "PASS" ? "pass" : "fail"}">${item.verdict}</span><span>${item.analysis_score}/100</span><span class="muted">${item.agent_error_type || "正常完成"}</span></div>`).join("");
}

async function poll() {
  const response = await fetch("/api/status"); state = await response.json();
  const elapsed = Math.min((Date.now() / 1000) - startedAt, state.minimum_presentation_seconds || 10);
  const fraction = Math.max(0, elapsed / (state.minimum_presentation_seconds || 10));
  const step = Math.min(stages.length - 1, Math.floor(fraction * stages.length));
  document.querySelector("#progress-bar").style.width = `${Math.round(fraction * 100)}%`;
  document.querySelector("#timer").textContent = `${Math.max(0, Math.ceil((state.minimum_presentation_seconds || 10) - elapsed))}s`;
  document.querySelector("#step-label").textContent = `评测步骤 ${step + 1}/${stages.length}`;
  renderStages(step);
  if ((state.status === "completed" || state.status === "failed") && elapsed >= (state.minimum_presentation_seconds || 10)) {
    if (state.summary) displayResults(state.summary);
    else document.querySelector("#status-line").textContent = state.error || "评测未完成。";
    return;
  }
  window.setTimeout(poll, 250);
}

async function start() {
  await fetch("/api/start", {method:"POST"});
  startedAt = Date.now() / 1000;
  renderStages(0);
  poll();
}
start();
