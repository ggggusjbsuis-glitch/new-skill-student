const labels = { startup:"启动审计", data_type:"数据类型", traceability:"可追溯性", output_qa:"表格与图表 QA", contamination:"防污染", robustness:"鲁棒性", scientific_claims:"科学表述" };
let suite;
let active = 0;

function summary() {
  const scores = suite.cases.map(item => item.score);
  document.querySelector("#total").textContent = suite.total;
  document.querySelector("#passed").textContent = `${suite.passed}/${suite.total}`;
  document.querySelector("#average").textContent = Math.round(scores.reduce((a, b) => a + b, 0) / scores.length);
  document.querySelector("#generated").textContent = new Date(suite.generated_at_utc).toLocaleString("zh-CN", { dateStyle:"short", timeStyle:"short" });
  const state = document.querySelector("#suite-status");
  state.textContent = suite.failed ? `${suite.failed} 项待处理` : "回归通过";
  state.className = `suite-status ${suite.failed ? "fail" : "pass"}`;
  document.querySelector("#case-count").textContent = suite.total;
}

function render() {
  const item = suite.cases[active];
  document.querySelector("#case-list").innerHTML = suite.cases.map((entry, index) => `<button class="case-button ${index === active ? "active" : ""}" data-index="${index}"><strong>${entry.case_id}</strong><small>${entry.verdict} | ${entry.score}/100 | ${entry.grade}</small></button>`).join("");
  document.querySelectorAll(".case-button").forEach(button => button.onclick = () => { active = Number(button.dataset.index); render(); });
  document.querySelector("#case-id").textContent = item.case_id;
  document.querySelector("#title").textContent = item.verdict === "PASS" ? "预期异常已被识别" : "存在未识别的预期异常";
  const verdict = document.querySelector("#verdict"); verdict.textContent = item.verdict; verdict.className = `verdict ${item.verdict === "PASS" ? "pass" : "fail"}`;
  document.querySelector("#score").textContent = item.score; document.querySelector("#grade").textContent = item.grade;
  document.querySelector("#score-bar").style.width = `${item.score}%`;
  document.querySelector("#classification").textContent = item.classification || "未识别";
  document.querySelector("#mainline").textContent = item.mainline_status || "未识别";
  document.querySelector("#expected").textContent = item.expected_codes.join(", ");
  document.querySelector("#dimensions").innerHTML = Object.entries(item.dimensions).map(([name, value]) => `<div class="dimension"><label>${labels[name] || name}</label><div class="bar"><span style="width:${value.score / value.max * 100}%"></span></div><b>${value.score}/${value.max}</b></div>`).join("");
  document.querySelector("#finding-count").textContent = `${item.findings.length} 项`;
  document.querySelector("#findings").innerHTML = item.findings.length ? item.findings.map(finding => `<li><div class="finding-meta"><span class="severity">${finding.severity}</span><span class="code">${finding.code}</span></div><div>${finding.message}</div><small class="evidence">${finding.evidence || "无额外证据"}</small></li>`).join("") : "<li class=\"empty\">未发现异常。</li>";
}

fetch("../reports/evidence_claim_regression_suite/suite_summary.json")
  .then(response => { if (!response.ok) throw new Error("无法读取回归汇总"); return response.json(); })
  .then(data => { suite = data; summary(); render(); })
  .catch(error => { document.querySelector("#title").textContent = error.message; document.querySelector("#suite-status").textContent = "读取失败"; document.querySelector("#suite-status").className = "suite-status fail"; });
