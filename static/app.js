const form = document.querySelector("#chat-form");
const promptField = document.querySelector("#prompt");
const sendButton = document.querySelector("#send");
const messagesElement = document.querySelector("#messages");
const welcome = document.querySelector("#welcome");
const notice = document.querySelector("#notice");
const connection = document.querySelector("#connection");

const messages = [];

function addMessage(role, content) {
  const article = document.createElement("article");
  article.className = `message ${role}`;

  const label = document.createElement("div");
  label.className = "message-label";
  label.textContent = role === "user" ? "You" : "Gemini";

  const text = document.createElement("p");
  text.className = "message-text";
  text.textContent = content;

  article.append(label, text);
  messagesElement.append(article);
  article.scrollIntoView({ behavior: "smooth", block: "end" });
  return text;
}

async function checkConnection() {
  try {
    const response = await fetch("/api/health");
    const status = await response.json();
    connection.classList.toggle("ready", status.configured);
    connection.querySelector(".status-dot").classList.toggle("ready", status.configured);
    connection.lastChild.textContent = status.configured ? "Ready to chat" : "API key needed";
  } catch {
    connection.lastChild.textContent = "Server unavailable";
  }
}

document.querySelectorAll(".suggestion").forEach((button) => {
  button.addEventListener("click", () => {
    promptField.value = button.textContent;
    promptField.focus();
    form.requestSubmit();
  });
});

promptField.addEventListener("input", () => {
  promptField.style.height = "auto";
  promptField.style.height = `${Math.min(promptField.scrollHeight, 180)}px`;
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const content = promptField.value.trim();
  if (!content || sendButton.disabled) return;

  welcome.hidden = true;
  notice.textContent = "";
  messages.push({ role: "user", content });
  addMessage("user", content);
  promptField.value = "";
  promptField.style.height = "auto";
  sendButton.disabled = true;
  const replyElement = addMessage("assistant", "Thinking…");

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ messages }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || `Request failed (${response.status}).`);

    replyElement.textContent = result.reply;
    messages.push({ role: "assistant", content: result.reply });
  } catch (error) {
    replyElement.textContent = "I couldn’t complete that request.";
    notice.textContent = error.message;
    messages.pop();
  } finally {
    sendButton.disabled = false;
    promptField.focus();
  }
});

checkConnection();
