const wsUrl =
  (location.protocol === "https:" ? "wss://" : "ws://") + location.host + "/ws";

const log = document.getElementById("log");
const form = document.getElementById("composer");
const input = document.getElementById("text");
const statusEl = document.getElementById("status");

function addMessage(message) {
  const row = document.createElement("div");
  row.className = "msg " + (message.sender === "user" ? "user" : "bot");

  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = message.text;

  row.appendChild(bubble);
  log.appendChild(row);
  log.scrollTop = log.scrollHeight;
}

function addSystem(text) {
  const row = document.createElement("div");
  row.className = "msg system";
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = text;
  row.appendChild(bubble);
  log.appendChild(row);
  log.scrollTop = log.scrollHeight;
}

let socket;

function connect() {
  socket = new WebSocket(wsUrl);

  socket.onopen = () => {
    statusEl.textContent = "connected";
  };

  socket.onclose = () => {
    statusEl.textContent = "reconnecting…";
    setTimeout(connect, 2000);
  };

  socket.onmessage = (event) => {
    const data = JSON.parse(event.data);
    if (data.type === "history") {
      log.replaceChildren();
      data.messages.forEach(addMessage);
    } else if (data.type === "message") {
      addMessage(data);
    } else if (data.type === "error") {
      addSystem(data.text);
    }
  };
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const text = input.value.trim();
  if (!text || !socket || socket.readyState !== WebSocket.OPEN) return;
  socket.send(JSON.stringify({ type: "send", text }));
  input.value = "";
  input.focus();
});

connect();
