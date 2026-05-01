const API_URL = "http://localhost:8000/analyze";
const QR_API_URL = "http://localhost:8000/analyze/qr";
const REQUEST_TIMEOUT_MS = 35000;
const loadingMessages = [
  "Extracting links...",
  "Checking threat databases...",
  "Analysing message content...",
];
const qrLoadingMessages = [
  "Reading QR code...",
  "Extracting hidden content...",
  "Analysing QR destination...",
];

const messageInput = document.getElementById("messageInput");
const charCount = document.getElementById("charCount");
const analyzeButton = document.getElementById("analyzeButton");
const inputCard = document.getElementById("inputCard");
const textTab = document.getElementById("textTab");
const qrTab = document.getElementById("qrTab");
const textPanel = document.getElementById("textPanel");
const qrPanel = document.getElementById("qrPanel");
const qrFile = document.getElementById("qrFile");
const qrPreview = document.getElementById("qrPreview");
const loadingCard = document.getElementById("loadingCard");
const loadingText = document.getElementById("loadingText");
const resultCard = document.getElementById("resultCard");
const errorCard = document.getElementById("errorCard");
const verdictBadge = document.getElementById("verdictBadge");
const confidenceText = document.getElementById("confidenceText");
const decisionDescriptionText = document.getElementById("decisionDescriptionText");
const explanationText = document.getElementById("explanationText");
const recommendationText = document.getElementById("recommendationText");
const qrResultSection = document.getElementById("qrResultSection");
const qrText = document.getElementById("qrText");
const urlSection = document.getElementById("urlSection");
const urlRows = document.getElementById("urlRows");
const flagsSection = document.getElementById("flagsSection");
const flagTags = document.getElementById("flagTags");
const resetButton = document.getElementById("resetButton");

let loadingTimer = null;
let activeMode = "text";

function setLoading(isLoading) {
  analyzeButton.disabled = isLoading || !canAnalyze();
  inputCard.classList.toggle("hidden", isLoading);
  loadingCard.classList.toggle("hidden", !isLoading);

  if (isLoading) {
    let index = 0;
    const messages = activeMode === "qr" ? qrLoadingMessages : loadingMessages;
    loadingText.textContent = messages[index];
    loadingTimer = window.setInterval(() => {
      index = (index + 1) % messages.length;
      loadingText.textContent = messages[index];
    }, 900);
  } else if (loadingTimer) {
    window.clearInterval(loadingTimer);
    loadingTimer = null;
  }
}

function updateInputState() {
  const length = messageInput.value.length;
  charCount.textContent = `${length} ${length === 1 ? "character" : "characters"}`;
  analyzeButton.disabled = !canAnalyze();
  analyzeButton.textContent = activeMode === "qr" ? "Analyse QR Code" : "Analyse Message";
}

function canAnalyze() {
  if (activeMode === "qr") {
    return Boolean(qrFile.files[0]);
  }

  return messageInput.value.trim().length >= 10;
}

function setMode(mode) {
  activeMode = mode;
  const isQr = mode === "qr";

  textTab.classList.toggle("active", !isQr);
  qrTab.classList.toggle("active", isQr);
  textTab.setAttribute("aria-selected", String(!isQr));
  qrTab.setAttribute("aria-selected", String(isQr));
  textPanel.classList.toggle("hidden", isQr);
  qrPanel.classList.toggle("hidden", !isQr);
  resultCard.classList.add("hidden");
  errorCard.classList.add("hidden");
  updateInputState();
}

function verdictClass(verdict) {
  if (verdict === "SCAM") return "scam";
  if (verdict === "SUSPICIOUS") return "suspicious";
  return "safe";
}

function renderUrls(urls) {
  urlRows.innerHTML = "";
  urlSection.classList.toggle("hidden", urls.length === 0);

  urls.forEach((item) => {
    const row = document.createElement("tr");
    const statusClass = item.status.toLowerCase();
    row.innerHTML = `
      <td>${escapeHtml(item.url)}</td>
      <td><span class="status ${statusClass}">${item.status}</span></td>
      <td>${item.threat_feed_hit ? "Yes" : "No"}</td>
    `;
    urlRows.appendChild(row);
  });
}

function renderFlags(flags) {
  flagTags.innerHTML = "";
  flagsSection.classList.toggle("hidden", flags.length === 0);

  flags.forEach((flag) => {
    const tag = document.createElement("span");
    tag.className = "tag";
    tag.textContent = flag;
    flagTags.appendChild(tag);
  });
}

function renderResult(data) {
  const badgeClass = verdictClass(data.verdict);
  verdictBadge.className = `verdict-badge ${badgeClass}`;
  verdictBadge.textContent = data.verdict;
  confidenceText.textContent = `Confidence ${Math.round((data.confidence || 0) * 100)}%`;
  decisionDescriptionText.textContent = decisionDescription(data);
  explanationText.textContent = data.explanation || "No explanation was returned.";
  recommendationText.textContent = data.recommendation || "Verify the message through a trusted contact method.";
  renderQrText(data.qr_text);
  renderUrls(data.urls_found || []);
  renderFlags(data.flags || []);
  resultCard.classList.remove("hidden");
}

function decisionDescription(data) {
  const verdict = data.verdict || "SAFE";
  const urlCount = Array.isArray(data.urls_found) ? data.urls_found.length : 0;
  const flagCount = Array.isArray(data.flags) ? data.flags.length : 0;
  const sourceText = data.qr_text ? "decoded QR content" : "message text";
  const checkSummary = `MessageGuard reviewed the ${sourceText}, extracted ${urlCount} ${urlCount === 1 ? "link" : "links"}, compared link signals against threat checks, and looked for ${flagCount} ${flagCount === 1 ? "warning phrase" : "warning phrases"} in the wording.`;

  if (verdict === "SCAM") {
    return `${checkSummary} The final decision is SCAM, which means the request contains strong signs of fraud or a dangerous destination. Treat the message as unsafe. Do not click links, scan related QR codes, send money, buy gift cards, share passwords, or reply with personal information. If the message claims to be from a bank, delivery company, government office, or family member, contact them using a phone number or website you already trust. This result is also saved to the Overview history so a caregiver or adult child can review what happened and follow up if needed.`;
  }

  if (verdict === "SUSPICIOUS") {
    return `${checkSummary} The final decision is SUSPICIOUS, which means the scan found enough warning signs that the message should not be trusted immediately. It may include pressure, unusual wording, account-related claims, an unfamiliar link, or a request that needs outside confirmation. Do not act on the message until you verify it through a separate trusted channel. If this involves money, account access, delivery fees, or personal details, ask a trusted family member or the adult child connected to the account to review it first. This request is saved in Overview so the family can track patterns over time.`;
  }

  return `${checkSummary} The final decision is SAFE, which means the scan did not find strong scam signals in the text, QR content, or extracted links. This does not guarantee the message is legitimate, because scammers can use clean wording or new links that have not been reported yet. It does mean the current evidence looks low risk. If the message came from someone unexpected, asks for money, or requests private information, still verify it through a trusted contact method before taking action. The scan is saved in Overview so safe, suspicious, and scam requests can be reviewed together later.`;
}

function renderQrText(decodedText) {
  const hasQrText = Boolean(decodedText);
  qrResultSection.classList.toggle("hidden", !hasQrText);
  qrText.textContent = decodedText || "";
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

async function analyzeMessage() {
  const text = messageInput.value.trim();
  if (text.length < 10) return;

  resultCard.classList.add("hidden");
  errorCard.classList.add("hidden");
  setLoading(true);

  try {
    const response = await fetch(API_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });

    if (!response.ok) {
      throw new Error(`Request failed with ${response.status}`);
    }

    const data = await response.json();
    setLoading(false);
    renderResult(data);
  } catch (error) {
    setLoading(false);
    errorCard.classList.remove("hidden");
  }
}

async function analyzeQrCode() {
  const file = qrFile.files[0];
  if (!file) return;

  const body = new FormData();
  body.append("file", file);

  resultCard.classList.add("hidden");
  errorCard.classList.add("hidden");
  setLoading(true);

  const controller = new AbortController();
  const timeout = window.setTimeout(() => {
    controller.abort();
  }, REQUEST_TIMEOUT_MS);

  try {
    const response = await fetch(QR_API_URL, {
      method: "POST",
      body,
      signal: controller.signal,
    });
    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || `Request failed with ${response.status}`);
    }

    setLoading(false);
    renderResult(data);
  } catch (error) {
    setLoading(false);
    errorCard.classList.remove("hidden");
  } finally {
    window.clearTimeout(timeout);
  }
}

function analyzeActiveInput() {
  if (activeMode === "qr") {
    analyzeQrCode();
    return;
  }

  analyzeMessage();
}

function resetForm() {
  messageInput.value = "";
  qrFile.value = "";
  qrPreview.removeAttribute("src");
  qrPreview.classList.add("hidden");
  updateInputState();
  resultCard.classList.add("hidden");
  errorCard.classList.add("hidden");
  inputCard.classList.remove("hidden");

  if (activeMode === "qr") {
    qrFile.focus();
  } else {
    messageInput.focus();
  }
}

function updateQrPreview() {
  const file = qrFile.files[0];
  resultCard.classList.add("hidden");
  errorCard.classList.add("hidden");

  if (!file) {
    qrPreview.removeAttribute("src");
    qrPreview.classList.add("hidden");
    updateInputState();
    return;
  }

  qrPreview.src = URL.createObjectURL(file);
  qrPreview.classList.remove("hidden");
  updateInputState();
}

messageInput.addEventListener("input", updateInputState);
textTab.addEventListener("click", () => setMode("text"));
qrTab.addEventListener("click", () => setMode("qr"));
qrFile.addEventListener("change", updateQrPreview);
analyzeButton.addEventListener("click", analyzeActiveInput);
resetButton.addEventListener("click", resetForm);
updateInputState();
