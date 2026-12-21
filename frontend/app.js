// Backend address. In Docker, nginx proxies /api to the backend, so calls
// go to this same origin. For local development (python -m http.server 5500),
// call the backend started with: uvicorn app.main:app --reload
const API_BASE =
  window.location.port === "5500" ? "http://127.0.0.1:8000" : "";

const messagesEl = document.getElementById("messages");
const chatForm = document.getElementById("chat-form");
const messageInput = document.getElementById("message-input");
const sendButton = document.getElementById("send-button");

// One conversation per browser tab; the backend keeps history per session_id
let sessionId = sessionStorage.getItem("sessionId");
if (!sessionId) {
  sessionId = `${Date.now()}-${Math.random().toString(36).substring(2)}`;
  sessionStorage.setItem("sessionId", sessionId);
}

// ---------- Rendering ----------

function addMessage(kind, text) {
  const el = document.createElement("div");
  el.className = `message ${kind}`;

  if (kind === "ai" || kind === "customer") {
    const sender = document.createElement("span");
    sender.className = "sender";
    sender.textContent = kind === "ai" ? "AI" : "You";
    el.appendChild(sender);
  }

  // textContent (not innerHTML) so messages can never inject HTML
  el.appendChild(document.createTextNode(text));

  messagesEl.appendChild(el);
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return el;
}

// Show which documents an answer came from, e.g. "Sources: policy.pdf (p. 2)"
function addSources(messageEl, sources) {
  if (!sources || sources.length === 0) return;

  const el = document.createElement("div");
  el.className = "sources";
  el.textContent =
    "Sources: " +
    sources.map((s) => `${s.filename} (p. ${s.page})`).join(", ");

  messageEl.appendChild(el);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function showTyping() {
  const el = document.createElement("div");
  el.className = "message ai typing";
  el.textContent = "AI is typing…";
  messagesEl.appendChild(el);
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return el;
}

// ---------- API helpers ----------

async function postJson(path, body) {
  const response = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body)
  });

  let data = null;
  try {
    data = await response.json();
  } catch {
    // Non-JSON response; handled below
  }

  if (!response.ok) {
    throw new Error(errorMessage(response.status, data));
  }

  return data;
}

function errorMessage(status, data) {
  const detail = data && data.detail;

  // FastAPI validation errors (422) come back as a list
  if (Array.isArray(detail)) {
    return detail.map((d) => d.msg).join(". ");
  }

  if (typeof detail === "string") {
    return detail;
  }

  return `Request failed (${status}).`;
}

// ---------- Chat ----------

async function sendMessage(text) {
  addMessage("customer", text);

  messageInput.disabled = true;
  sendButton.disabled = true;
  const typing = showTyping();

  try {
    const data = await postJson("/api/chat", {
      session_id: sessionId,
      message: text
    });
    typing.remove();
    const el = addMessage("ai", data.answer);
    addSources(el, data.sources);
  } catch (err) {
    typing.remove();
    addMessage(
      "error",
      err instanceof TypeError
        ? "Can't reach the support server. Please try again later."
        : err.message
    );
  } finally {
    messageInput.disabled = false;
    sendButton.disabled = false;
    messageInput.focus();
  }
}

chatForm.addEventListener("submit", (event) => {
  event.preventDefault();

  const text = messageInput.value.trim();
  if (!text) return;

  messageInput.value = "";
  sendMessage(text);
});

// ---------- Start ----------

addMessage("ai", "Hello! How can I help you today?");
messageInput.focus();
