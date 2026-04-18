const API_BASE = "/api/v1/evaluations";

const state = {
  status: "idle",
  result: null,
};

const els = {
  analyzeForm: document.querySelector("#analyze-form"),
  caseLoader: document.querySelector("#case-loader"),
  caseIdInput: document.querySelector("#case-id-input"),
  sampleButton: document.querySelector("#sample-button"),
  emptyState: document.querySelector("#empty-state"),
  resultContent: document.querySelector("#result-content"),
  resultLabel: document.querySelector("#result-label"),
  scoreRing: document.querySelector("#score-ring"),
  scoreValue: document.querySelector("#score-value"),
  summaryBand: document.querySelector("#summary-band"),
  caseStatus: document.querySelector("#case-status"),
  confidenceLevel: document.querySelector("#confidence-level"),
  analysisMethod: document.querySelector("#analysis-method"),
  signalList: document.querySelector("#signal-list"),
  traceList: document.querySelector("#trace-list"),
  feedbackForm: document.querySelector("#feedback-form"),
  feedbackState: document.querySelector("#feedback-state"),
  toast: document.querySelector("#toast"),
};

function splitList(value) {
  return value
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
}

function setBusy(form, isBusy) {
  form.querySelectorAll("button, input, textarea").forEach((node) => {
    node.disabled = isBusy;
  });
}

function showToast(message) {
  els.toast.textContent = message;
  els.toast.classList.remove("hidden");
  window.clearTimeout(showToast.timer);
  showToast.timer = window.setTimeout(() => els.toast.classList.add("hidden"), 4200);
}

async function request(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });

  if (!response.ok) {
    let detail = response.statusText;
    try {
      const payload = await response.json();
      detail = payload.detail || detail;
    } catch {
      detail = response.statusText;
    }
    throw new Error(Array.isArray(detail) ? detail.map((item) => item.msg).join(", ") : detail);
  }

  if (response.status === 204) {
    return null;
  }

  return response.json();
}

function buildAnalyzePayload(form) {
  const data = new FormData(form);
  const payload = {
    external_id: data.get("external_id").trim(),
    title: data.get("title").trim(),
    company: data.get("company").trim(),
    description: data.get("description").trim(),
    location: data.get("location").trim(),
    metadata: { source: "frontend_mvp" },
  };

  const optionalFields = ["url", "ocr_text", "salary_range"];
  optionalFields.forEach((field) => {
    const value = data.get(field).trim();
    if (value) payload[field] = value;
  });

  const emails = splitList(data.get("emails") || "");
  const domains = splitList(data.get("domains") || "");
  if (emails.length) payload.emails = emails;
  if (domains.length) payload.domains = domains;

  return payload;
}

function labelText(label) {
  const value = label || "pending";
  return value.replaceAll("_", " ");
}

function scorePercent(score) {
  return Math.round((Number(score) || 0) * 100);
}

function renderResult(result) {
  state.status = "result_ready";
  state.result = result;

  els.emptyState.classList.add("hidden");
  els.resultContent.classList.remove("hidden");
  els.caseIdInput.value = result.case_id;

  const percent = scorePercent(result.final_score);
  els.resultLabel.textContent = labelText(result.final_label);
  els.resultLabel.className = `risk-${result.final_label || "pending"}`;
  els.scoreValue.textContent = `${percent}%`;
  els.scoreRing.style.setProperty("--score-deg", `${percent * 3.6}deg`);
  els.caseStatus.textContent = result.status || "-";
  els.confidenceLevel.textContent = result.confidence?.level || "-";
  els.analysisMethod.textContent = result.analysis_method || "-";
  els.summaryBand.textContent = result.explanation?.summary || "Analysis complete.";

  els.signalList.innerHTML = "";
  const signals = result.signals || [];
  if (!signals.length) {
    const item = document.createElement("li");
    const message = document.createElement("p");
    message.textContent = "No significant signals were returned.";
    item.appendChild(message);
    els.signalList.appendChild(item);
  } else {
    signals.slice(0, 6).forEach((signal) => {
      const item = document.createElement("li");
      const heading = document.createElement("strong");
      const code = document.createElement("span");
      const score = document.createElement("span");
      const description = document.createElement("p");

      code.textContent = signal.code;
      score.textContent = `${scorePercent(signal.score)}%`;
      description.textContent = signal.description || "Signal returned by the analysis engine.";

      heading.append(code, score);
      item.append(heading, description);
      els.signalList.appendChild(item);
    });
  }

  els.traceList.innerHTML = "";
  (result.analysis_trace || []).forEach((entry) => {
    const item = document.createElement("li");
    const heading = document.createElement("strong");
    const detail = document.createElement("p");
    heading.textContent = `${entry.step} / ${entry.status}`;
    detail.textContent = entry.detail || "";
    item.append(heading, detail);
    els.traceList.appendChild(item);
  });

  els.feedbackForm.reset();
  els.feedbackState.textContent = "Not submitted";
  window.history.replaceState(null, "", `?case_id=${result.case_id}`);
}

async function analyze(event) {
  event.preventDefault();
  setBusy(els.analyzeForm, true);
  state.status = "submitting";

  try {
    const payload = buildAnalyzePayload(els.analyzeForm);
    const result = await request(`${API_BASE}/`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    renderResult(result);
    showToast("Analysis complete.");
  } catch (error) {
    state.status = "error";
    showToast(error.message || "Analysis failed.");
  } finally {
    setBusy(els.analyzeForm, false);
  }
}

async function loadCase(caseId) {
  if (!caseId) return;
  state.status = "loading_case";
  try {
    const result = await request(`${API_BASE}/${caseId}`);
    renderResult(result);
    showToast("Case loaded.");
  } catch (error) {
    state.status = "error";
    showToast(error.message || "Could not load case.");
  }
}

async function submitFeedback(event) {
  event.preventDefault();
  if (!state.result) {
    showToast("Analyze or load a case first.");
    return;
  }

  setBusy(els.feedbackForm, true);
  state.status = "feedback_submitting";

  const data = new FormData(els.feedbackForm);
  const payload = {
    predicted_score: state.result.final_score,
    actual_label: data.get("actual_label"),
    model_version: state.result.analysis_method || null,
    comment: data.get("comment")?.trim() || null,
  };

  try {
    await request(`${API_BASE}/${state.result.case_id}/feedback`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    state.status = "feedback_saved";
    els.feedbackState.textContent = "Saved";
    showToast("Feedback saved.");
  } catch (error) {
    state.status = "error";
    showToast(error.message || "Feedback failed.");
  } finally {
    setBusy(els.feedbackForm, false);
  }
}

function fillSample() {
  els.analyzeForm.elements.external_id.value = `demo-${Date.now()}`;
  els.analyzeForm.elements.company.value = "Acme Corp";
  els.analyzeForm.elements.title.value = "URGENT remote assistant needed";
  els.analyzeForm.elements.location.value = "Remote";
  els.analyzeForm.elements.url.value = "https://acme-careers.example/job-offer";
  els.analyzeForm.elements.salary_range.value = "$900/week";
  els.analyzeForm.elements.description.value =
    "We are hiring immediately for a remote assistant role. No experience needed. Daily pay available after Telegram onboarding.";
  els.analyzeForm.elements.emails.value = "recruiter@gmail.com";
  els.analyzeForm.elements.domains.value = "acme-careers.example";
  els.analyzeForm.elements.ocr_text.value = "";
}

els.analyzeForm.addEventListener("submit", analyze);
els.feedbackForm.addEventListener("submit", submitFeedback);
els.sampleButton.addEventListener("click", fillSample);
els.caseLoader.addEventListener("submit", (event) => {
  event.preventDefault();
  loadCase(els.caseIdInput.value.trim());
});

const initialCaseId = new URLSearchParams(window.location.search).get("case_id");
if (initialCaseId) {
  els.caseIdInput.value = initialCaseId;
  loadCase(initialCaseId);
}
