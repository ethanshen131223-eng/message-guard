const API_BASE_URL =
  window.location.protocol.startsWith("http") && window.location.port === "8000"
    ? window.location.origin
    : "http://localhost:8000";
const REGISTER_URL = `${API_BASE_URL}/register`;
const LOGIN_URL = `${API_BASE_URL}/login`;
const authForms = document.querySelectorAll(".auth-form");

authForms.forEach((form) => {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const status = form.querySelector(".auth-status");
    if (!form.checkValidity()) {
      form.reportValidity();
      showStatus(status, "Please complete the required fields before continuing.", "error");
      return;
    }

    const submitButton = form.querySelector('button[type="submit"]');
    submitButton.disabled = true;

    try {
      if (form.id === "signupForm") {
        await registerAccount(form, status);
      } else {
        await loginAccount(form, status);
      }
    } catch (error) {
      showStatus(status, error.message || "Something went wrong. Please try again.", "error");
    } finally {
      submitButton.disabled = false;
    }
  });
});

async function registerAccount(form, status) {
  const formData = new FormData(form);
  const payload = {
    full_name: formData.get("fullName"),
    email: formData.get("email"),
    password: formData.get("password"),
    protected_adult_name: formData.get("protectedAdultName"),
    protected_adult_age: Number(formData.get("protectedAdultAge")),
    adult_child_email: formData.get("adultChildEmail"),
    adult_child_contact: formData.get("adultChildContact"),
    plan: formData.get("plan"),
    reason: formData.get("reason"),
  };

  const result = await postJson(REGISTER_URL, payload);
  saveAccount(result.account);
  const emailNotice = emailStatusMessage(result.email);
  showStatus(
    status,
    `Account registered for ${result.account.protected_adult_name}. Adult-child alerts will go to ${result.account.adult_child_email}.${emailNotice}`,
    "success",
  );
  appendComposeLink(status, result.email);
  openComposeDraft(result.email);
  form.reset();
}

async function loginAccount(form, status) {
  const formData = new FormData(form);
  const result = await postJson(LOGIN_URL, {
    email: formData.get("email"),
    password: formData.get("password"),
  });

  saveAccount(result.account);
  showStatus(status, `Signed in as ${result.account.full_name}.`, "success");
}

async function postJson(url, payload) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    if (response.status === 404) {
      throw new Error("Account route not found. Restart the FastAPI backend so /register and /login are loaded.");
    }

    throw new Error(data.detail || `Request failed with ${response.status}`);
  }

  return data;
}

function saveAccount(account) {
  window.localStorage.setItem("messageguard_account", JSON.stringify(account));
}

function showStatus(element, message, type) {
  if (!element) return;

  element.textContent = message;
  element.className = `auth-status ${type}`;
}

function emailStatusMessage(email) {
  if (!email) return "";
  if (email.sent) return ` Demo email sent to ${email.recipient}.`;
  if (email.saved && email.compose_url) {
    return ` Demo email was also saved to the local outbox. You can open a prefilled draft for ${email.recipient}.`;
  }
  if (email.saved) return ` Demo email saved to local outbox because SMTP sending is not configured.`;
  if (email.error && email.compose_url) {
    return ` Direct SMTP delivery failed: ${email.error}. A prefilled draft is ready for ${email.recipient}.`;
  }
  if (email.error) return ` Demo email failed: ${email.error}`;
  if (email.compose_url) return ` Your default mail app will open a prefilled draft to ${email.recipient}.`;
  if (email.enabled === false) return ` Demo email not sent yet: configure SMTP settings in .env.`;
  return "";
}

function appendComposeLink(element, email) {
  if (!element || !email?.compose_url || email.sent) return;

  const separator = document.createTextNode(" ");
  const link = document.createElement("a");
  link.href = email.compose_url;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  link.textContent = "Open email draft";
  element.append(separator, link);
}

function openComposeDraft(email) {
  if (!email?.compose_url || email.sent) return;

  window.open(email.compose_url, "_blank", "noopener,noreferrer");
}
