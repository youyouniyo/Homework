const screens = {
  main: document.querySelector("#screen-main"),
  progress: document.querySelector("#screen-progress"),
  result: document.querySelector("#screen-result"),
  admin: document.querySelector("#screen-admin"),
};

let currentScreenName = "main";
let currentUserIsAdmin = false;

const detailText = {
  "S-001": {
    title: "핵심 결론을 문서 상단에 요약",
    body: "문서 상단에 목적, 결론, 후속 액션을 먼저 제시합니다.",
  },
  "S-002": {
    title: "표 제목과 컬럼 의미 보강",
    body: "상태 / 담당 / 일정 대신 작업 상태 / 담당 부서 / 완료 예정일처럼 의미가 분명한 컬럼명을 사용합니다.",
  },
};

document.querySelectorAll(".admin-nav-item, .manage-card").forEach((button) => {
  button.addEventListener("click", () => showAdminView(button.dataset.adminView));
});

document.querySelector("#adminMenuButton").addEventListener("click", () => showScreen("admin"));

document.querySelector("#newEvaluationButton").addEventListener("click", () => showScreen("main"));

document.querySelector("#startButton").addEventListener("click", async () => {
  const url = document.querySelector("#urlInput").value;
  try {
    await fetchJson("/api/evaluations", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    });
  } catch (error) {
    console.error("평가 요청 실패", error);
  }
  showScreen("progress");
  window.setTimeout(() => showScreen("result"), 1800);
});

document.querySelectorAll("[data-suggestion]").forEach((element) => {
  element.addEventListener("click", () => selectSuggestion(element.dataset.suggestion));
});

async function fetchJson(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    throw new Error(`${url} failed: ${response.status}`);
  }
  return response.json();
}

async function loadUser() {
  try {
    const user = await fetchJson("/api/me");
    document.querySelector("#greeting").textContent = `안녕하세요. ${user.user_name}님`;
    applyAdminVisibility(user.is_admin);
  } catch (error) {
    console.error("사용자 정보 조회 실패", error);
    applyAdminVisibility(false);
  }
}

function applyAdminVisibility(isAdmin) {
  currentUserIsAdmin = Boolean(isAdmin);
  updateAdminMenuVisibility();

  if (!isAdmin && screens.admin.classList.contains("active")) {
    showScreen("main");
  }
}

function updateAdminMenuVisibility() {
  document.querySelectorAll("[data-admin-only='true']").forEach((element) => {
    element.classList.toggle("is-hidden", !currentUserIsAdmin || currentScreenName !== "main");
  });
}

async function loadAdmin() {
  try {
    const [dashboard, criteria, prompts, settings, models, history] = await Promise.all([
      fetchJson("/api/admin/dashboard"),
      fetchJson("/api/admin/criteria"),
      fetchJson("/api/admin/prompts"),
      fetchJson("/api/admin/settings"),
      fetchJson("/api/admin/models"),
      fetchJson("/api/admin/history"),
    ]);

    renderAdminDashboard(dashboard);
    renderCriteria(criteria);
    renderPrompts(prompts);
    renderSettings(settings);
    renderModels(models);
    renderAdminHistory(history);
  } catch (error) {
    console.error("Admin 데이터 조회 실패", error);
    document.querySelector("#adminMetrics").innerHTML = `<div class="panel-error">Admin 권한 또는 서버 상태를 확인하세요.</div>`;
  }
}

function showScreen(name) {
  if (name === "admin") {
    const adminTab = document.querySelector("[data-admin-only='true']");
    if (adminTab && adminTab.classList.contains("is-hidden")) {
      return showScreen("main");
    }
  }

  Object.entries(screens).forEach(([screenName, screen]) => {
    screen.classList.toggle("active", screenName === name);
  });
  currentScreenName = name;
  updateAdminMenuVisibility();
  if (name === "admin") {
    loadAdmin();
  }
}

function showAdminView(name) {
  document.querySelectorAll(".admin-view").forEach((view) => {
    view.classList.toggle("active", view.id === `admin-${name}`);
  });
  document.querySelectorAll(".admin-nav-item").forEach((button) => {
    button.classList.toggle("active", button.dataset.adminView === name);
  });
}

function selectSuggestion(id) {
  document.querySelectorAll(".suggestion").forEach((button) => {
    button.classList.toggle("active", button.dataset.suggestion === id);
  });

  const previewTarget = document.querySelector(`#preview [data-suggestion="${id}"]`);
  if (previewTarget) {
    previewTarget.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  const detail = detailText[id];
  if (detail) {
    document.querySelector("#suggestionDetail").innerHTML = `
      <strong>${detail.title}</strong>
      <p>${detail.body}</p>
      <button class="primary">반영하기</button>
    `;
  }
}

function renderAdminDashboard(dashboard) {
  const metrics = dashboard.metrics;
  document.querySelector("#adminMetrics").innerHTML = `
    <div class="metric"><span>오늘 평가 문서</span><strong>${metrics.today_documents}</strong></div>
    <div class="metric"><span>일일 평가 점수</span><strong>${metrics.daily_average_score}</strong></div>
    <div class="metric"><span>평균 완료 시간</span><strong>${metrics.average_duration_seconds}초</strong></div>
    <div class="metric"><span>실패 건수</span><strong>${metrics.failed_count}</strong></div>
    <div class="metric"><span>활성 기준</span><strong>${metrics.active_criteria_version}</strong></div>
  `;

  document.querySelector("#adminRecentHistory").innerHTML = renderHistoryRows(dashboard.recent_jobs);
  document.querySelector("#adminSettingsSummary").innerHTML = `
    <div class="section-title">시스템 설정</div>
    <div class="setting-row"><span>raw response 저장</span><strong>${dashboard.settings.save_raw_llm_response ? "ON" : "OFF"}</strong></div>
    <div class="setting-row"><span>chunk 최대 token</span><strong>${dashboard.settings.chunk_max_tokens}</strong></div>
    <div class="setting-row"><span>Comparison 모델</span><strong>${dashboard.settings.comparison_model}</strong></div>
    <div class="setting-row"><span>등급 경계값</span><strong>${JSON.stringify(dashboard.settings.grade_boundaries)}</strong></div>
  `;
}

function renderCriteria(criteria) {
  const activeWeight = criteria
    .filter((item) => item.active)
    .reduce((total, item) => total + Number(item.weight || 0), 0);

  document.querySelector("#criteriaList").innerHTML = `
    <article class="admin-card criterion-card criterion-new">
      <div>
        <strong>새 평가 기준</strong>
        <p class="muted">draft 기준을 추가한 뒤 활성화할 수 있습니다.</p>
      </div>
      <label>기준명 <input data-field="name" data-kind="criteria-new" data-id="new" value=""></label>
      <label>버전 <input data-field="version" data-kind="criteria-new" data-id="new" value="draft"></label>
      <label>가중치 <input data-field="weight" data-kind="criteria-new" data-id="new" type="number" min="0" max="100" value="0"></label>
      <label>Threshold <input data-field="threshold" data-kind="criteria-new" data-id="new" type="number" min="0" max="100" value="70"></label>
      <label class="checkbox-label">활성 <input data-field="active" data-kind="criteria-new" data-id="new" type="checkbox"></label>
      <button class="primary small" data-create="criteria">추가</button>
    </article>
    <div class="criteria-summary">
      <strong>활성 기준 가중치 합계 ${activeWeight}%</strong>
      <span>활성화된 기준만 실제 Evaluator 프롬프트에 반영됩니다.</span>
    </div>
    ${criteria.map((item) => `
    <article class="admin-card criterion-card">
      <div>
        <strong>${escapeHtml(item.criterion_id)}</strong>
        <p class="muted">${escapeHtml(item.version)} · ${item.active ? "활성" : "비활성"}</p>
      </div>
      <label>기준명 <input data-field="name" data-kind="criteria" data-id="${item.criterion_id}" value="${escapeAttr(item.name)}"></label>
      <label>버전 <input data-field="version" data-kind="criteria" data-id="${item.criterion_id}" value="${escapeAttr(item.version)}"></label>
      <label>가중치 <input data-field="weight" data-kind="criteria" data-id="${item.criterion_id}" type="number" value="${item.weight}"></label>
      <label>Threshold <input data-field="threshold" data-kind="criteria" data-id="${item.criterion_id}" type="number" value="${item.threshold}"></label>
      <label class="checkbox-label">활성 <input data-field="active" data-kind="criteria" data-id="${item.criterion_id}" type="checkbox" ${item.active ? "checked" : ""}></label>
      <button class="primary small" data-save="criteria" data-id="${item.criterion_id}">저장</button>
    </article>
  `).join("")}
  `;
  bindAdminSaveButtons();
}

function renderPrompts(prompts) {
  document.querySelector("#promptList").innerHTML = prompts.map((item) => `
    <article class="admin-card">
      <div>
        <strong>${item.role}</strong>
        <p class="muted">${item.file_name}</p>
      </div>
      <label>Version <input data-field="version" data-kind="prompts" data-id="${item.prompt_id}" value="${item.version}"></label>
      <label>Active <input data-field="active" data-kind="prompts" data-id="${item.prompt_id}" type="checkbox" ${item.active ? "checked" : ""}></label>
      <button class="primary small" data-save="prompts" data-id="${item.prompt_id}">저장</button>
    </article>
  `).join("");
  bindAdminSaveButtons();
}

function renderSettings(settings) {
  document.querySelector("#settingsForm").innerHTML = `
    <label class="form-row">Raw LLM Response 저장 <input id="settingRaw" type="checkbox" ${settings.save_raw_llm_response ? "checked" : ""}></label>
    <label class="form-row">Raw 보관일 <input id="settingRetention" type="number" value="${settings.raw_response_retention_days}"></label>
    <label class="form-row">Chunk 최대 token <input id="settingChunk" type="number" value="${settings.chunk_max_tokens}"></label>
    <label class="form-row">Comparison 모델 <input id="settingComparison" value="${settings.comparison_model}"></label>
    <label class="form-row">Timeout 초 <input id="settingTimeout" type="number" value="${settings.timeout_seconds}"></label>
    <label class="form-row">Retry 횟수 <input id="settingRetry" type="number" value="${settings.retry_count}"></label>
    <label class="form-row">등급 경계값 JSON <textarea id="settingGrade">${JSON.stringify(settings.grade_boundaries)}</textarea></label>
    <button class="primary" id="saveSettings">시스템 설정 저장</button>
  `;
  document.querySelector("#saveSettings").addEventListener("click", saveSettings);
}

function renderModels(models) {
  document.querySelector("#modelList").innerHTML = models.map((item) => `
    <article class="admin-card">
      <div>
        <strong>${item.role}</strong>
        <p class="muted">${item.provider}</p>
      </div>
      <label>Model <input data-field="model_name" data-kind="models" data-id="${item.model_id}" value="${item.model_name}"></label>
      <label>Timeout <input data-field="timeout_seconds" data-kind="models" data-id="${item.model_id}" type="number" value="${item.timeout_seconds}"></label>
      <label>Active <input data-field="active" data-kind="models" data-id="${item.model_id}" type="checkbox" ${item.active ? "checked" : ""}></label>
      <button class="primary small" data-save="models" data-id="${item.model_id}">저장</button>
    </article>
  `).join("");
  bindAdminSaveButtons();
}

function renderAdminHistory(history) {
  document.querySelector("#adminHistory").innerHTML = renderHistoryRows(history);
}

function renderHistoryRows(history) {
  if (!history || history.length === 0) {
    return `<tr><td colspan="5">평가 이력이 없습니다.</td></tr>`;
  }
  return history.map((job) => {
    const grade = job.result?.grade || "N/A";
    const title = job.result?.page_title || "평가 대기 문서";
    return `
      <tr>
        <td>${title}</td>
        <td>${job.internal_url}</td>
        <td>${job.status}</td>
        <td><span class="history-grade ${grade.toLowerCase()}">${grade}</span></td>
        <td>${job.user_name}</td>
      </tr>
    `;
  }).join("");
}

function bindAdminSaveButtons() {
  document.querySelectorAll("[data-save]").forEach((button) => {
    button.addEventListener("click", () => saveAdminItem(button.dataset.save, button.dataset.id));
  });
  document.querySelectorAll("[data-create]").forEach((button) => {
    button.addEventListener("click", () => createAdminItem(button.dataset.create));
  });
}

async function createAdminItem(kind) {
  const inputs = document.querySelectorAll(`[data-kind="${kind}-new"][data-id="new"]`);
  const payload = {};

  inputs.forEach((input) => {
    payload[input.dataset.field] = input.type === "checkbox" ? input.checked : numberOrText(input.value);
  });

  if (kind === "criteria" && !String(payload.name || "").trim()) {
    alert("평가 기준명을 입력하세요.");
    return;
  }

  await fetchJson(`/api/admin/${kind}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  await loadAdmin();
}

async function saveAdminItem(kind, id) {
  const inputs = document.querySelectorAll(`[data-kind="${kind}"][data-id="${id}"]`);
  const payload = {};
  if (kind === "criteria") payload.criterion_id = id;
  if (kind === "prompts") payload.prompt_id = id;
  if (kind === "models") payload.model_id = id;

  inputs.forEach((input) => {
    payload[input.dataset.field] = input.type === "checkbox" ? input.checked : numberOrText(input.value);
  });

  await fetchJson(`/api/admin/${kind}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  await loadAdmin();
}

async function saveSettings() {
  let gradeBoundaries = {};
  try {
    gradeBoundaries = JSON.parse(document.querySelector("#settingGrade").value);
  } catch (error) {
    alert("등급 경계값 JSON 형식을 확인하세요.");
    return;
  }

  await fetchJson("/api/admin/settings", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      save_raw_llm_response: document.querySelector("#settingRaw").checked,
      raw_response_retention_days: Number(document.querySelector("#settingRetention").value),
      chunk_max_tokens: Number(document.querySelector("#settingChunk").value),
      comparison_model: document.querySelector("#settingComparison").value,
      timeout_seconds: Number(document.querySelector("#settingTimeout").value),
      retry_count: Number(document.querySelector("#settingRetry").value),
      grade_boundaries: gradeBoundaries,
    }),
  });
  await loadAdmin();
}

function numberOrText(value) {
  return value !== "" && !Number.isNaN(Number(value)) ? Number(value) : value;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function escapeAttr(value) {
  return escapeHtml(value);
}

loadUser();
