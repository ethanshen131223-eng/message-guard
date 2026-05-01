const HISTORY_API_URL = "http://localhost:8000/history";

const requestsChecked = document.getElementById("requestsChecked");
const requestsRecent = document.getElementById("requestsRecent");
const scamsBlocked = document.getElementById("scamsBlocked");
const scamsRecent = document.getElementById("scamsRecent");
const adultChildAlerts = document.getElementById("adultChildAlerts");
const lastAlert = document.getElementById("lastAlert");
const safeRequests = document.getElementById("safeRequests");
const overviewStatus = document.getElementById("overviewStatus");
const historyRows = document.getElementById("historyRows");
const analyticsGrid = document.getElementById("analyticsGrid");
const notificationList = document.getElementById("notificationList");
const patternGrid = document.getElementById("patternGrid");
const scamTrendTotal = document.getElementById("scamTrendTotal");
const scamTrendYAxis = document.getElementById("scamTrendYAxis");
const scamTrendGrid = document.getElementById("scamTrendGrid");
const scamTrendLine = document.getElementById("scamTrendLine");
const scamTrendPoints = document.getElementById("scamTrendPoints");
const scamTrendLabels = document.getElementById("scamTrendLabels");

async function loadHistory() {
  try {
    const response = await fetch(HISTORY_API_URL);
    if (!response.ok) {
      throw new Error(`Request failed with ${response.status}`);
    }

    const data = await response.json();
    renderOverview(data);
    overviewStatus.textContent = "Synced from saved JSON history.";
    overviewStatus.className = "overview-load-status success";
  } catch (error) {
    renderOverview({ summary: {}, requests: [], notifications: [], patterns: [] });
    overviewStatus.textContent = "Could not load saved history. Make sure the backend is running on localhost:8000.";
    overviewStatus.className = "overview-load-status error";
  }
}

function renderOverview(data) {
  const summary = data.summary || {};
  const requests = data.requests || [];
  const notifications = data.notifications || [];
  const patterns = data.patterns || [];

  requestsChecked.textContent = summary.requests_checked || 0;
  requestsRecent.textContent = `${summary.requests_last_7_days || 0} in the last 7 days`;
  scamsBlocked.textContent = summary.scams_blocked || 0;
  scamsRecent.textContent = `${summary.scams_last_7_days || 0} high-risk messages this week`;
  adultChildAlerts.textContent = summary.adult_child_alerts || 0;
  lastAlert.textContent = summary.last_notification_at
    ? `Last sent ${formatDate(summary.last_notification_at)}`
    : "No alerts sent yet";
  safeRequests.textContent = summary.safe_requests || 0;

  renderRequests(requests);
  renderAnalytics(requests, notifications);
  renderNotifications(notifications);
  renderPatterns(patterns);
  renderScamTrend(requests);
}

function renderAnalytics(requests, notifications) {
  analyticsGrid.innerHTML = "";

  if (!requests.length) {
    analyticsGrid.innerHTML = `<p class="overview-empty">More analytics will appear after saved scans are available.</p>`;
    return;
  }

  const scamCount = requests.filter((item) => item.verdict === "SCAM").length;
  const suspiciousCount = requests.filter((item) => item.verdict === "SUSPICIOUS").length;
  const riskCount = scamCount + suspiciousCount;
  const riskRate = Math.round((riskCount / requests.length) * 100);
  const alertRate = Math.round((notifications.length / requests.length) * 100);
  const qrCount = requests.filter((item) => item.source === "QR code").length;
  const textCount = requests.length - qrCount;
  const latestRisk = requests.find((item) => item.verdict === "SCAM" || item.verdict === "SUSPICIOUS");

  const cards = [
    {
      label: "Risk rate",
      value: `${riskRate}%`,
      detail: `${riskCount} of ${requests.length} scans were scam or suspicious`,
      tone: riskRate >= 50 ? "warning" : "safe",
    },
    {
      label: "Source mix",
      value: `${textCount}/${qrCount}`,
      detail: "Text scans / QR scans",
      tone: "neutral",
    },
    {
      label: "Notification rate",
      value: `${alertRate}%`,
      detail: `${notifications.length} adult child alerts from saved scans`,
      tone: alertRate > 0 ? "warning" : "safe",
    },
    {
      label: "Latest risk",
      value: latestRisk ? latestRisk.verdict : "None",
      detail: latestRisk ? latestRisk.request : "No risky scans saved yet",
      tone: latestRisk && latestRisk.verdict === "SCAM" ? "danger" : "neutral",
    },
  ];

  cards.forEach((item) => {
    const card = document.createElement("article");
    card.className = `analytics-card ${item.tone}`;
    card.innerHTML = `
      <span>${escapeHtml(item.label)}</span>
      <strong>${escapeHtml(item.value)}</strong>
      <p>${escapeHtml(item.detail)}</p>
    `;
    analyticsGrid.appendChild(card);
  });
}

function renderScamTrend(requests) {
  const series = buildScamSeries(requests);
  const maxCount = Math.max(1, ...series.map((item) => item.count));
  const chartWidth = 700;
  const chartHeight = 260;
  const padding = { top: 20, right: 20, bottom: 34, left: 28 };
  const usableWidth = chartWidth - padding.left - padding.right;
  const usableHeight = chartHeight - padding.top - padding.bottom;

  const points = series.map((item, index) => {
    const x = padding.left + (usableWidth / Math.max(series.length - 1, 1)) * index;
    const y = padding.top + usableHeight - (item.count / maxCount) * usableHeight;
    return { ...item, x, y };
  });

  scamTrendTotal.textContent = `${series.reduce((sum, item) => sum + item.count, 0)} total scams`;
  scamTrendLine.setAttribute("points", points.map((point) => `${point.x},${point.y}`).join(" "));

  scamTrendGrid.innerHTML = "";
  scamTrendPoints.innerHTML = "";
  scamTrendLabels.innerHTML = "";
  scamTrendYAxis.innerHTML = "";

  const yTicks = [maxCount, Math.ceil(maxCount / 2), 0];
  yTicks.forEach((tick) => {
    const y = padding.top + usableHeight - (tick / maxCount) * usableHeight;
    const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
    line.setAttribute("x1", padding.left);
    line.setAttribute("x2", chartWidth - padding.right);
    line.setAttribute("y1", y);
    line.setAttribute("y2", y);
    line.setAttribute("class", "scam-grid-line");
    scamTrendGrid.appendChild(line);

    const label = document.createElement("span");
    label.textContent = tick;
    scamTrendYAxis.appendChild(label);
  });

  points.forEach((point) => {
    const circle = document.createElementNS("http://www.w3.org/2000/svg", "circle");
    circle.setAttribute("cx", point.x);
    circle.setAttribute("cy", point.y);
    circle.setAttribute("r", "6");
    circle.setAttribute("class", point.count > 0 ? "scam-point active" : "scam-point");
    scamTrendPoints.appendChild(circle);

    const label = document.createElement("span");
    label.innerHTML = `<strong>${escapeHtml(point.label)}</strong><small>${point.count}</small>`;
    scamTrendLabels.appendChild(label);
  });
}

function buildScamSeries(requests) {
  const today = new Date();
  const days = [];

  for (let offset = 6; offset >= 0; offset -= 1) {
    const date = new Date(today);
    date.setHours(0, 0, 0, 0);
    date.setDate(today.getDate() - offset);
    days.push({
      key: dateKey(date),
      label: new Intl.DateTimeFormat(undefined, { weekday: "short" }).format(date),
      count: 0,
    });
  }

  requests.forEach((item) => {
    if (item.verdict !== "SCAM") return;

    const createdAt = new Date(item.created_at);
    if (Number.isNaN(createdAt.getTime())) return;

    const match = days.find((day) => day.key === dateKey(createdAt));
    if (match) {
      match.count += 1;
    }
  });

  return days;
}

function dateKey(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function renderRequests(requests) {
  historyRows.innerHTML = "";

  if (!requests.length) {
    historyRows.innerHTML = `
      <tr>
        <td colspan="5" class="overview-empty">No saved scans yet. Run a scan in the Security Hub to start syncing history.</td>
      </tr>
    `;
    return;
  }

  requests.slice(0, 20).forEach((item) => {
    const row = document.createElement("tr");
    const verdict = item.verdict || "SAFE";
    row.innerHTML = `
      <td>${escapeHtml(formatDate(item.created_at))}</td>
      <td>${escapeHtml(item.request || "Saved scan")}</td>
      <td>${escapeHtml(item.source || "Text message")}</td>
      <td><span class="status ${statusClass(verdict)}">${escapeHtml(verdict)}</span></td>
      <td>${escapeHtml(item.action || "Reviewed")}</td>
    `;
    historyRows.appendChild(row);
  });
}

function renderNotifications(notifications) {
  notificationList.innerHTML = "";

  if (!notifications.length) {
    notificationList.innerHTML = `<p class="overview-empty">No adult child notifications have been sent yet.</p>`;
    return;
  }

  notifications.slice(0, 8).forEach((item) => {
    const notification = document.createElement("article");
    notification.className = `notification-item ${item.verdict === "SCAM" ? "high" : ""}`;
    notification.innerHTML = `
      <span>Sent ${escapeHtml(formatDate(item.created_at))}</span>
      <strong>${escapeHtml(item.title || "Notification sent")}</strong>
      <p>${escapeHtml(item.message || "Adult child was notified about this request.")}</p>
    `;
    notificationList.appendChild(notification);
  });
}

function renderPatterns(patterns) {
  patternGrid.innerHTML = "";

  if (!patterns.length) {
    patternGrid.innerHTML = `<p class="overview-empty">Scam patterns will appear after flagged scans are saved.</p>`;
    return;
  }

  patterns.forEach((item) => {
    const card = document.createElement("article");
    const count = Number(item.count || 0);
    card.innerHTML = `
      <strong>${escapeHtml(item.label || "Warning sign")}</strong>
      <span>${count} ${count === 1 ? "request" : "requests"}</span>
    `;
    patternGrid.appendChild(card);
  });
}

function statusClass(verdict) {
  if (verdict === "SCAM") return "malicious";
  if (verdict === "SUSPICIOUS") return "suspicious";
  return "safe";
}

function formatDate(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";

  return new Intl.DateTimeFormat(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  }).format(date);
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

loadHistory();
