const API = "";

// ── Auth ──────────────────────────────────────────────────────
function getToken() { return localStorage.getItem("token"); }
function getUsername() { return localStorage.getItem("username"); }

function authHeaders() {
  return { "Content-Type": "application/json", "Authorization": `Bearer ${getToken()}` };
}

async function apiFetch(path, options = {}) {
  const res = await fetch(API + path, {
    ...options,
    headers: { ...authHeaders(), ...(options.headers || {}) },
  });
  if (res.status === 401) { logout(); return null; }
  return res;
}

function switchAuthTab(tab) {
  document.querySelectorAll(".auth-tab").forEach(t => t.classList.remove("active"));
  document.getElementById("loginForm").classList.toggle("hidden", tab !== "login");
  document.getElementById("registerForm").classList.toggle("hidden", tab !== "register");
  if (event && event.currentTarget) event.currentTarget.classList.add("active");
  else document.querySelectorAll(".auth-tab")[tab === "login" ? 0 : 1].classList.add("active");
  if (tab === "register") resetRegisterForm();
  document.getElementById("loginError").textContent = "";
}

async function doLogin() {
  const username = document.getElementById("loginUsername").value.trim();
  const password = document.getElementById("loginPassword").value;
  const errEl = document.getElementById("loginError");
  errEl.textContent = "";
  if (!username || !password) { errEl.textContent = "Fill in all fields."; return; }
  const res = await fetch(`${API}/login`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  const data = await res.json();
  if (!res.ok) { errEl.textContent = data.detail || "Login failed."; return; }
  localStorage.setItem("token", data.token);
  localStorage.setItem("username", data.username);
  showApp();
}

async function doSendOTP(resend = false) {
  const username = document.getElementById("regUsername").value.trim();
  const email    = document.getElementById("regEmail").value.trim();
  const password = document.getElementById("regPassword").value;
  const code     = document.getElementById("phoneCode").value;
  const number   = document.getElementById("regPhone").value.trim().replace(/^0+/, "");
  const phone    = code + number;
  const errEl    = document.getElementById("registerError");
  errEl.textContent = "";

  if (!username || !email || !password || !number) {
    errEl.textContent = "Please fill in all fields including phone number."; return;
  }

  const btn = document.getElementById("sendOtpBtn");
  btn.disabled = true; btn.textContent = "Sending...";

  const res = await fetch(`${API}/send-otp`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, email, password, phone }),
  });
  const data = await res.json();
  btn.disabled = false;
  btn.innerHTML = '<i data-lucide="send"></i> Send Verification Code';
  lucide.createIcons();

  if (!res.ok) { errEl.textContent = data.detail || "Failed to send OTP."; return; }

  document.getElementById("regStep1").classList.add("hidden");
  document.getElementById("regStep2").classList.remove("hidden");
  document.getElementById("step1-indicator").classList.remove("active");
  document.getElementById("step1-indicator").classList.add("done");
  document.getElementById("step2-indicator").classList.add("active");
  document.getElementById("otpSentMsg").textContent = `Code sent to ${phone}`;
  document.getElementById("otpCode").focus();
  lucide.createIcons();
  if (resend) { document.getElementById("otpError").textContent = "New code sent!"; }
}

async function doVerifyOTP() {
  const code  = document.getElementById("phoneCode").value;
  const number = document.getElementById("regPhone").value.trim().replace(/^0+/, "");
  const phone = code + number;
  const otp   = document.getElementById("otpCode").value.trim();
  const errEl = document.getElementById("otpError");
  errEl.textContent = "";

  if (otp.length !== 6) { errEl.textContent = "Enter the 6-digit code."; return; }

  const res = await fetch(`${API}/verify-otp`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ phone, code: otp }),
  });
  const data = await res.json();
  if (!res.ok) { errEl.textContent = data.detail || "Verification failed."; return; }

  localStorage.setItem("token", data.token);
  localStorage.setItem("username", data.username);
  showApp();
}

async function doRegister() {
  // Fallback — not used in current UI (doSendOTP replaces it)
}

function showApp() {
  const auth = document.getElementById("authScreen");
  const app  = document.getElementById("appScreen");
  auth.style.display = "none";
  app.style.display  = "flex";
  app.classList.remove("hidden");
  document.getElementById("userBadge").innerHTML = `<i data-lucide="user" style="width:13px;height:13px;vertical-align:middle;margin-right:4px"></i>${getUsername()}`;
  lucide.createIcons();
  document.getElementById("date").valueAsDate = new Date();
  loadDashboard();
}

function logout() {
  localStorage.removeItem("token");
  localStorage.removeItem("username");
  document.getElementById("appScreen").style.display = "none";
  document.getElementById("authScreen").style.display = "flex";
  resetRegisterForm();
  switchAuthTab("login");
}

function resetRegisterForm() {
  ["regUsername", "regEmail", "regPassword", "regPhone", "otpCode"].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.value = "";
  });
  const regErr = document.getElementById("registerError");
  const otpErr = document.getElementById("otpError");
  if (regErr) regErr.textContent = "";
  if (otpErr) otpErr.textContent = "";
  document.getElementById("regStep1").classList.remove("hidden");
  document.getElementById("regStep2").classList.add("hidden");
  document.getElementById("step1-indicator").classList.remove("done");
  document.getElementById("step1-indicator").classList.add("active");
  document.getElementById("step2-indicator").classList.remove("active");
}

const CAT_COLORS = {
  "Food & Dining":     "#f97316",
  "Transport":         "#3b82f6",
  "Entertainment":     "#a855f7",
  "Shopping":          "#ec4899",
  "Bills & Utilities": "#14b8a6",
  "Health":            "#22c55e",
};
const CAT_ICONS = {
  "Food & Dining": "🍔", "Transport": "🚗", "Entertainment": "🎬",
  "Shopping": "🛍️", "Bills & Utilities": "💡", "Health": "🏥",
};

let pieChart = null;
let barChart = null;
let predictTimeout = null;

function showTab(name, el) {
  document.querySelectorAll(".tab").forEach(t => t.classList.remove("active"));
  document.querySelectorAll(".nav-item").forEach(n => n.classList.remove("active"));
  document.getElementById(`tab-${name}`).classList.add("active");
  if (el) el.classList.add("active");
  if (name === "dashboard") loadDashboard();
  if (name === "history") loadHistory();
  if (name === "budget") loadBudget();
  if (name === "insights") loadInsights();
  if (name === "advisor")  loadAdvisor();
}

// ── DASHBOARD ────────────────────────────────────────────────
async function loadDashboard() {
  const [summary, expenses, monthly, anomalies] = await Promise.all([
    apiFetch("/summary").then(r => r.json()),
    apiFetch("/expenses").then(r => r.json()),
    apiFetch("/monthly").then(r => r.json()),
    apiFetch("/anomalies").then(r => r.json()),
  ]);

  const cats = Object.keys(summary.by_category);
  document.getElementById("statsRow").innerHTML = `
    <div class="stat-card"><div class="label">Total Spent</div><div class="value">PKR ${summary.total.toLocaleString()}</div></div>
    <div class="stat-card"><div class="label">Transactions</div><div class="value">${expenses.length}</div></div>
    <div class="stat-card"><div class="label">Categories</div><div class="value">${cats.length}</div></div>
    <div class="stat-card"><div class="label">Top Category</div><div class="value" style="font-size:1rem">${topCategory(summary.by_category)}</div></div>
  `;

  renderPie(summary.by_category);
  renderBar(monthly);
  renderAnomalyBanner(anomalies);

  const recent = expenses.slice(0, 6);
  document.getElementById("recentList").innerHTML = recent.map(e => `
    <div class="recent-item">
      <div>
        <div class="desc">${e.description}</div>
        <div style="font-size:0.75rem;color:#64748b">${e.date} · <span style="color:${CAT_COLORS[e.category]}">${e.category}</span></div>
      </div>
      <div class="amt">PKR ${e.amount.toLocaleString()}</div>
    </div>
  `).join("") || "<div style='color:#64748b;font-size:0.85rem;padding:0.5rem 0'>No expenses yet.</div>";
}

function renderAnomalyBanner(anomalies) {
  const el = document.getElementById("anomalyBanner");
  if (!anomalies.length) { el.innerHTML = ""; return; }
  el.innerHTML = `
    <div class="anomaly-banner">
      <h3>⚠️ Anomaly Alerts (${anomalies.length})</h3>
      ${anomalies.map(a => `
        <div class="anomaly-item">
          <span class="anomaly-icon">⚠️</span>
          <div>
            <div class="anomaly-desc">${a.description} — PKR ${a.amount.toLocaleString()}</div>
            <div class="anomaly-reason">${a.reason}</div>
          </div>
        </div>
      `).join("")}
    </div>`;
}

function topCategory(by_cat) {
  if (!Object.keys(by_cat).length) return "—";
  return Object.entries(by_cat).sort((a, b) => b[1] - a[1])[0][0];
}

function renderPie(by_category) {
  const ctx = document.getElementById("pieChart").getContext("2d");
  if (pieChart) pieChart.destroy();
  const labels = Object.keys(by_category);
  if (!labels.length) return;
  pieChart = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels,
      datasets: [{ data: Object.values(by_category), backgroundColor: labels.map(l => CAT_COLORS[l] || "#7c3aed"), borderWidth: 2, borderColor: "#161823" }]
    },
    options: { plugins: { legend: { labels: { color: "#94a3b8", font: { size: 12 } } } }, cutout: "65%" }
  });
}

function renderBar(monthly) {
  const ctx = document.getElementById("barChart").getContext("2d");
  if (barChart) barChart.destroy();
  if (!monthly.length) return;
  barChart = new Chart(ctx, {
    type: "bar",
    data: {
      labels: monthly.map(m => m.month),
      datasets: [{
        label: "PKR Spent",
        data: monthly.map(m => m.total),
        backgroundColor: "#7c3aed99",
        borderColor: "#7c3aed",
        borderWidth: 1,
        borderRadius: 6,
      }]
    },
    options: {
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: "#64748b" }, grid: { color: "#2d3748" } },
        y: { ticks: { color: "#64748b" }, grid: { color: "#2d3748" } },
      }
    }
  });
}

// ── ADD EXPENSE ───────────────────────────────────────────────
function autoPredict() {
  clearTimeout(predictTimeout);
  const desc = document.getElementById("desc").value.trim();
  if (desc.length < 3) { document.getElementById("predictedCategory").textContent = "Start typing..."; return; }
  predictTimeout = setTimeout(async () => {
    const res = await apiFetch("/predict", {
      method: "POST",
      body: JSON.stringify({ description: desc }),
    });
    const data = await res.json();
    const badge = document.getElementById("predictedCategory");
    badge.textContent = `${CAT_ICONS[data.category] || ""} ${data.category}`;
    badge.style.background = (CAT_COLORS[data.category] || "#7c3aed") + "22";
    badge.style.color = CAT_COLORS[data.category] || "#a78bfa";
  }, 400);
}

async function addExpense() {
  const desc = document.getElementById("desc").value.trim();
  const amount = parseFloat(document.getElementById("amount").value);
  const date = document.getElementById("date").value;
  const msg = document.getElementById("addMsg");
  if (!desc || !amount || !date) { msg.style.color = "#ef4444"; msg.textContent = "Fill in all fields."; return; }
  const res = await apiFetch("/expenses", {
    method: "POST",
    body: JSON.stringify({ description: desc, amount, date }),
  });
  if (res.ok) {
    const data = await res.json();
    msg.style.color = "#4ade80"; msg.textContent = "Expense added!";
    document.getElementById("desc").value = "";
    document.getElementById("amount").value = "";
    document.getElementById("predictedCategory").textContent = "Start typing...";
    setTimeout(() => msg.textContent = "", 2000);
    if (data.is_anomaly) showToast(`⚠️ Unusual expense detected!\n${data.reason}`);
  }
}

// ── HISTORY ───────────────────────────────────────────────────
async function loadHistory() {
  const filterCat = document.getElementById("filterCat").value;
  const search = document.getElementById("searchInput").value.toLowerCase();
  const [expenses, anomalies] = await Promise.all([
    apiFetch("/expenses").then(r => r.json()),
    apiFetch("/anomalies").then(r => r.json()),
  ]);
  const anomalyIds = new Set(anomalies.map(a => a.id));
  const anomalyReasons = Object.fromEntries(anomalies.map(a => [a.id, a.reason]));

  let filtered = expenses;
  if (filterCat) filtered = filtered.filter(e => e.category === filterCat);
  if (search) filtered = filtered.filter(e => e.description.toLowerCase().includes(search));

  document.getElementById("expenseTable").innerHTML = filtered.map(e => {
    const isAnom = anomalyIds.has(e.id);
    const flag = isAnom ? `<span class="anomaly-flag" title="${anomalyReasons[e.id]}">⚠️</span>` : "";
    return `
      <tr ${isAnom ? 'style="background:#f9731608"' : ""}>
        <td>${e.date}</td>
        <td>${e.description}${flag}</td>
        <td><span class="cat-pill" style="background:${CAT_COLORS[e.category]}22;color:${CAT_COLORS[e.category]}">${CAT_ICONS[e.category] || ""} ${e.category}</span></td>
        <td style="${isAnom ? "color:#f97316;font-weight:600" : ""}">PKR ${e.amount.toLocaleString()}</td>
        <td><button class="delete-btn" onclick="deleteExpense(${e.id})">✕</button></td>
      </tr>`;
  }).join("") || `<tr><td colspan="5" style="color:#64748b;text-align:center;padding:2rem">No expenses found.</td></tr>`;
}

async function deleteExpense(id) {
  await apiFetch(`/expenses/${id}`, { method: "DELETE" });
  loadHistory();
}

function exportCSV() {
  window.location.href = `${API}/expenses/export?token=${getToken()}`;
}

// ── BUDGET ────────────────────────────────────────────────────
async function loadBudget() {
  const { limits, spent } = await apiFetch("/budgets").then(r => r.json());
  const categories = Object.keys(CAT_COLORS);
  document.getElementById("budgetCards").innerHTML = categories.map(cat => {
    const limit = limits[cat] || 0;
    const spentAmt = spent[cat] || 0;
    const pct = limit > 0 ? Math.min((spentAmt / limit) * 100, 100) : 0;
    const color = pct >= 100 ? "#ef4444" : pct >= 80 ? "#f97316" : CAT_COLORS[cat];
    const alertClass = pct >= 100 ? "alert-over" : pct >= 80 ? "alert-warn" : "alert-ok";
    const alertText = pct >= 100 ? "Over budget!" : pct >= 80 ? "Almost there" : limit > 0 ? "On track" : "No limit set";
    return `
      <div class="budget-card">
        <div class="budget-card-header">
          <div class="budget-cat-name">${CAT_ICONS[cat]} ${cat}</div>
          <span class="alert-badge ${alertClass}">${alertText}</span>
        </div>
        <div class="progress-bar-bg">
          <div class="progress-bar-fill" style="width:${pct}%;background:${color}"></div>
        </div>
        <div class="budget-amounts">
          PKR ${spentAmt.toLocaleString()} spent ${limit > 0 ? `/ PKR ${limit.toLocaleString()} limit` : "(no limit)"}
        </div>
        <div class="budget-input-row">
          <input type="number" id="budget-${cat}" placeholder="Set limit (PKR)" value="${limit || ""}" min="0"/>
          <button class="btn-save-budget" onclick="saveBudget('${cat}')">Save</button>
        </div>
      </div>
    `;
  }).join("");
}

async function saveBudget(cat) {
  const val = parseFloat(document.getElementById(`budget-${cat}`).value);
  if (!val || val <= 0) return;
  await apiFetch("/budgets", {
    method: "POST",
    body: JSON.stringify({ category: cat, amount: val }),
  });
  loadBudget();
}

// ── INSIGHTS & FORECAST ───────────────────────────────────────
let forecastChart = null;

async function loadInsights() {
  const container = document.getElementById("insightCards");
  const tableEl = document.getElementById("forecastTable");
  container.innerHTML = `<div style="color:#64748b;font-size:0.85rem">Loading...</div>`;
  tableEl.innerHTML = "";

  try {
    const [insightsRes, forecastRes] = await Promise.all([
      apiFetch("/insights"),
      apiFetch("/forecast"),
    ]);

    const insights = insightsRes ? await insightsRes.json() : [];
    const forecastData = forecastRes ? await forecastRes.json() : { next_month: "", categories: {} };

    // Render insight cards
    if (!insights || !insights.length) {
      container.innerHTML = `
        <div class="insight-card info">
          <span class="insight-icon">💡</span>
          <div>
            <div class="insight-text">No insights yet</div>
            <div class="insight-detail">Add some expenses to start seeing smart insights about your spending.</div>
          </div>
        </div>`;
    } else {
      container.innerHTML = insights.map(i => `
        <div class="insight-card ${i.type}">
          <span class="insight-icon">${i.icon}</span>
          <div>
            <div class="insight-text">${i.text}</div>
            <div class="insight-detail">${i.detail}</div>
          </div>
        </div>
      `).join("");
    }

    renderForecastChart(forecastData);
    renderForecastTable(forecastData);

  } catch (err) {
    container.innerHTML = `<div style="color:#ef4444;font-size:0.85rem">Failed to load insights. Try refreshing.</div>`;
  }
}

function renderForecastChart(data) {
  const cats = Object.keys(data.categories);
  if (!cats.length) return;

  const ctx = document.getElementById("forecastChart").getContext("2d");
  if (forecastChart) forecastChart.destroy();

  forecastChart = new Chart(ctx, {
    type: "bar",
    data: {
      labels: cats,
      datasets: [{
        label: "Predicted (Next Month)",
        data: cats.map(c => data.categories[c].predicted),
        backgroundColor: cats.map(c => (CAT_COLORS[c] || "#7c3aed") + "99"),
        borderColor: cats.map(c => CAT_COLORS[c] || "#7c3aed"),
        borderWidth: 1,
        borderRadius: 6,
      }]
    },
    options: {
      plugins: { legend: { labels: { color: "#94a3b8" } } },
      scales: {
        x: { ticks: { color: "#64748b", maxRotation: 30 }, grid: { color: "#2d3748" } },
        y: { ticks: { color: "#64748b" }, grid: { color: "#2d3748" } },
      }
    }
  });
}

function renderForecastTable(data) {
  const cats = Object.keys(data.categories);
  if (!cats.length) {
    document.getElementById("forecastTable").innerHTML = `
      <div class="insight-card info">
        <span class="insight-icon">🔮</span>
        <div>
          <div class="insight-text">No forecast available yet</div>
          <div class="insight-detail">Add expenses over at least 2 months to enable ML-based forecasting.</div>
        </div>
      </div>`;
    return;
  }

  const totalPredicted = cats.reduce((s, c) => s + data.categories[c].predicted, 0);

  document.getElementById("forecastTable").innerHTML = `
    ${cats.map(cat => {
      const info = data.categories[cat];
      const trendHtml = info.trend === "up"
        ? `<span class="trend-up">▲ trending up</span>`
        : info.trend === "down"
        ? `<span class="trend-down">▼ trending down</span>`
        : "";
      return `
        <div class="forecast-row">
          <div class="forecast-cat">
            <span>${CAT_ICONS[cat] || ""}</span>
            <div>
              <div>${cat}</div>
              <div style="font-size:0.75rem;color:#64748b">${info.method === "linear_regression" ? `ML model ${trendHtml}` : "based on average"}</div>
            </div>
          </div>
          <div class="forecast-amt">PKR ${info.predicted.toLocaleString()}</div>
        </div>`;
    }).join("")}
    <div class="forecast-row" style="border-color:#7c3aed44;background:#7c3aed11">
      <div class="forecast-cat"><strong>Total Forecast</strong></div>
      <div class="forecast-amt" style="font-size:1rem">PKR ${totalPredicted.toLocaleString()}</div>
    </div>`;
}

// ── AI ADVISOR ────────────────────────────────────────────────
async function loadAdvisor() {
  const res = await apiFetch("/persona");
  if (!res) return;
  const p = await res.json();

  const distHtml = Object.entries(p.distribution)
    .filter(([, v]) => v > 0)
    .sort((a, b) => b[1] - a[1])
    .map(([cat, pct]) => `<span class="dist-pill" style="background:${CAT_COLORS[cat]}22;color:${CAT_COLORS[cat]}">${CAT_ICONS[cat]} ${cat} ${pct}%</span>`)
    .join("");

  document.getElementById("personaCard").innerHTML = `
    <div class="persona-icon">${p.icon}</div>
    <div>
      <div class="persona-name" style="color:${p.color}">${p.persona}</div>
      <div class="persona-method">Detected via ${p.method}</div>
      <div class="persona-tip">${p.tip}</div>
      <div class="persona-dist">${distHtml}</div>
    </div>`;
}

async function runQuery() {
  const q = document.getElementById("nlInput").value.trim();
  if (!q) return;
  const answerEl = document.getElementById("queryAnswer");
  answerEl.textContent = "Thinking...";
  answerEl.classList.remove("hidden");
  const res = await apiFetch("/query", { method: "POST", body: JSON.stringify({ query: q }) });
  if (!res) return;
  const data = await res.json();
  answerEl.textContent = data.answer;
}

const ADV_MAP = {
  "Data Analyst Agent":      { key: "analyst", icon: "📊" },
  "Budget Advisor Agent":    { key: "advisor", icon: "💰" },
  "Savings Coach Agent":     { key: "coach",   icon: "🎯" },
  "Financial Summary Agent": { key: "summary", icon: "📋" },
};
let lastAdvKey = null;

async function runAdvice() {
  const btn = document.getElementById("adviceBtn");
  btn.disabled = true; btn.textContent = "Analyzing...";
  document.getElementById("agentPipeline").classList.remove("hidden");
  lastAdvKey = null;

  Object.values(ADV_MAP).forEach(({ key }) => {
    document.getElementById(`st-${key}`).className = "adv-status";
    document.getElementById(`st-${key}`).textContent = "Waiting";
    document.getElementById(`adv-${key}`).className = "agent-card-adv";
    const o = document.getElementById(`out-${key}`);
    o.textContent = ""; o.classList.remove("visible");
  });

  try {
    const response = await fetch(`${API}/advice`, { headers: authHeaders() });
    const reader   = response.body.getReader();
    const decoder  = new TextDecoder();
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop();
      for (const line of lines) {
        if (!line.startsWith("data:")) continue;
        try {
          const ev = JSON.parse(line.replace(/^data:\s*/, ""));
          handleAdviceEvent(ev);
        } catch {}
      }
    }
  } catch (e) {
    showToast("Error connecting to AI advisor. Check your GROQ_API_KEY.");
  }
  btn.disabled = false; btn.textContent = "Generate Full Report";
}

function handleAdviceEvent({ agent, output }) {
  if (agent === "done" || agent === "error") {
    if (agent === "error") showToast("Advisor error: " + output);
    return;
  }
  if (lastAdvKey) {
    document.getElementById(`st-${lastAdvKey}`).className = "adv-status done";
    document.getElementById(`st-${lastAdvKey}`).textContent = "Done";
    document.getElementById(`adv-${lastAdvKey}`).className = "agent-card-adv done";
  }
  const info = ADV_MAP[agent];
  if (!info) return;
  const { key } = info;
  document.getElementById(`st-${key}`).className = "adv-status running";
  document.getElementById(`st-${key}`).textContent = "Running...";
  document.getElementById(`adv-${key}`).className = "agent-card-adv active";
  const out = document.getElementById(`out-${key}`);
  out.textContent = output;
  out.classList.add("visible");
  lastAdvKey = key;
}

// ── TOAST ─────────────────────────────────────────────────────
function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  setTimeout(() => el.classList.add("hidden"), 5000);
}

// ── INIT ──────────────────────────────────────────────────────
if (getToken()) {
  showApp();
} else {
  document.getElementById("authScreen").classList.remove("hidden");
  document.getElementById("appScreen").classList.add("hidden");
}
lucide.createIcons();
