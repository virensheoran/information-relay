# Information — Telegram Bot Web Relay Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A password-protected single-page web chat that relays one person's messages to a Telegram bot through the owner's user session, and streams the bot's replies back live.

**Architecture:** A FastAPI app serves a login page and a chat page, holds one always-on Telethon user session, and pushes messages to the browser over a WebSocket. The relay, history buffer, connection hub, and auth are small independent units behind narrow interfaces so each is testable with fakes and no network.

**Tech Stack:** Python 3.11+, FastAPI, uvicorn, Telethon, Jinja2, itsdangerous, python-dotenv, pytest, pytest-asyncio, httpx; Cloudflare Tunnel (`cloudflared`) for public access.

**Spec:** `docs/superpowers/specs/2026-12-14-telegram-bot-web-relay-design.md`

## Global Constraints

- Python 3.11 or newer.
- Host is Windows; run with `uvicorn`, start via `start.ps1`.
- Server binds `127.0.0.1` only; public access is via `cloudflared`.
- All secrets come from environment/`.env`; `.env` is never committed.
- Bot handle is configuration, not code: `BOT_USERNAME`, default in `.env.example` is `@GrpAnOnYmOusOsInT_bot`.
- Site name shown to the user is **Information**.
- v1 handles text only; any non-text message renders as the placeholder `[unsupported message]`.
- Message text is rendered with `textContent`, never `innerHTML`.

## Review Focus

- Bot replies with a photo, sticker, or file and no text — page must show `[unsupported message]`, never crash or silently drop the update.
- Bot never answers (offline) — the connection stays open and the page keeps working; no infinite spinner or hang.
- Telegram session is invalid at startup — the server fails with a clear message instead of serving a chat page that silently sends nothing.
- User input containing `<script>`, newlines, or emoji — rendered verbatim as text, no HTML injection, no mangling.
- Browser connects to `/ws` with no or a forged cookie — socket is closed immediately; no history and no send path is exposed.

---

### Task 1: Project scaffold, config, and repo

**Files:**
- Create: `requirements.txt`
- Create: `.gitignore`
- Create: `.env.example`
- Create: `config.py`
- Test: `tests/test_config.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `Settings` dataclass with fields `bot_username: str`, `site_password: str`, `tg_session: str`, `tg_api_id: int`, `tg_api_hash: str`, `secret_key: str`, `host: str`, `port: int`; and `load_settings(env: Mapping[str, str] | None = None) -> Settings`.

- [ ] **Step 1: Initialize repo and write the failing test**

Run: `git init` and create `.gitignore` with `__pycache__/`, `.env`, `.venv/`, `*.session`, `*.session-journal`.

`tests/test_config.py`:

```python
from config import load_settings

ENV = {
    "BOT_USERNAME": "@example_bot",
    "SITE_PASSWORD": "pw",
    "TG_SESSION": "session-string",
    "TG_API_ID": "12345",
    "TG_API_HASH": "hash",
    "SECRET_KEY": "secret",
}

def test_loads_required_values_and_defaults():
    s = load_settings(ENV)
    assert s.bot_username == "@example_bot"
    assert s.tg_api_id == 12345
    assert s.host == "127.0.0.1"
    assert s.port == 8000

def test_missing_required_value_raises():
    env = dict(ENV)
    del env["SITE_PASSWORD"]
    try:
        load_settings(env)
    except ValueError as exc:
        assert "SITE_PASSWORD" in str(exc)
    else:
        raise AssertionError("expected ValueError")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_config.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'config'`.

- [ ] **Step 3: Implement `config.py` and dependencies**

Write `requirements.txt` with `fastapi`, `uvicorn[standard]`, `telethon`, `jinja2`, `itsdangerous`, `python-dotenv`, `pytest`, `pytest-asyncio`, `httpx`.

In `config.py`, define the `Settings` frozen dataclass and `load_settings`, which reads the given mapping (or `os.environ`), raises `ValueError` naming the first missing required key, and parses `TG_API_ID`/`PORT` as `int`. `host` defaults `127.0.0.1`, `port` defaults `8000`.

Create `.env.example` with every key and the default bot handle `@GrpAnOnYmOusOsInT_bot`.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_config.py -v`
Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add requirements.txt .gitignore .env.example config.py tests/test_config.py
git commit -m "feat: project scaffold and config loading"
```

---

### Task 2: Auth (password check and signed cookie)

**Files:**
- Create: `app/__init__.py`
- Create: `app/auth.py`
- Test: `tests/test_auth.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `check_password(given: str, expected: str) -> bool`; `make_token(secret: str) -> str`; `verify_token(token: str, secret: str, max_age: int = 2592000) -> bool`.

- [ ] **Step 1: Write the failing test**

`tests/test_auth.py`:

```python
from app.auth import check_password, make_token, verify_token

def test_check_password():
    assert check_password("pw", "pw") is True
    assert check_password("nope", "pw") is False

def test_token_roundtrip():
    token = make_token("secret")
    assert verify_token(token, "secret") is True
    assert verify_token(token, "other-secret") is False
    assert verify_token("garbage", "secret") is False

def test_expired_token_rejected():
    token = make_token("secret")
    assert verify_token(token, "secret", max_age=-1) is False
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_auth.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app'`.

- [ ] **Step 3: Implement `app/auth.py`**

Use `hmac.compare_digest` for the password and `itsdangerous.URLSafeTimedSerializer(secret, salt="information-auth")` for tokens. `verify_token` returns `False` on any exception.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_auth.py -v`
Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add app/__init__.py app/auth.py tests/test_auth.py
git commit -m "feat: password check and signed session cookie"
```

---

### Task 3: Chat history buffer

**Files:**
- Create: `app/history.py`
- Test: `tests/test_history.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `ChatMessage` dataclass `(sender: str, text: str, ts: float)` with `to_dict() -> dict`; `ChatHistory(limit: int = 50)` with `add(sender: str, text: str, ts: float | None = None) -> ChatMessage` and `recent() -> list[ChatMessage]`.

- [ ] **Step 1: Write the failing test**

`tests/test_history.py`:

```python
from app.history import ChatHistory

def test_add_and_recent_preserve_order():
    h = ChatHistory(limit=5)
    h.add("user", "hi", ts=1.0)
    h.add("bot", "hello", ts=2.0)
    assert [m.text for m in h.recent()] == ["hi", "hello"]
    assert h.recent()[0].to_dict() == {"sender": "user", "text": "hi", "ts": 1.0}

def test_limit_drops_oldest():
    h = ChatHistory(limit=2)
    for i in range(4):
        h.add("user", str(i), ts=float(i))
    assert [m.text for m in h.recent()] == ["2", "3"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_history.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.history'`.

- [ ] **Step 3: Implement `app/history.py`**

Use `collections.deque(maxlen=limit)`; `ts` defaults to `time.time()`.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_history.py -v`
Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add app/history.py tests/test_history.py
git commit -m "feat: bounded chat history buffer"
```

---

### Task 4: WebSocket connection hub

**Files:**
- Create: `app/hub.py`
- Test: `tests/test_hub.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `ConnectionManager` with `async connect(ws) -> None`, `disconnect(ws) -> None`, `async broadcast(payload: dict) -> None`, and property `connection_count -> int`.

- [ ] **Step 1: Write the failing test**

`tests/test_hub.py`:

```python
import pytest
from app.hub import ConnectionManager

class FakeWS:
    def __init__(self):
        self.accepted = False
        self.sent = []
        self.alive = True
    async def accept(self):
        self.accepted = True
    async def send_json(self, payload):
        if not self.alive:
            raise RuntimeError("closed")
        self.sent.append(payload)

@pytest.mark.asyncio
async def test_connect_broadcast_disconnect():
    hub = ConnectionManager()
    a, b = FakeWS(), FakeWS()
    await hub.connect(a)
    await hub.connect(b)
    assert a.accepted and hub.connection_count == 2
    await hub.broadcast({"type": "message"})
    assert a.sent == b.sent == [{"type": "message"}]
    hub.disconnect(a)
    assert hub.connection_count == 1

@pytest.mark.asyncio
async def test_broadcast_drops_dead_socket():
    hub = ConnectionManager()
    a, b = FakeWS(), FakeWS()
    await hub.connect(a)
    await hub.connect(b)
    b.alive = False
    await hub.broadcast({"x": 1})
    assert hub.connection_count == 1
    assert a.sent == [{"x": 1}]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_hub.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.hub'`.

- [ ] **Step 3: Implement `app/hub.py`**

Keep a `set` of sockets. `broadcast` sends to each and removes any socket that raises. Add `asyncio_mode = auto` or a `pytest.ini` with `asyncio_mode = auto` if plain `pytest.mark.asyncio` is not picked up.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_hub.py -v`
Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add app/hub.py tests/test_hub.py pytest.ini
git commit -m "feat: websocket connection hub"
```

---

### Task 5: Telegram relay wrapper

**Files:**
- Create: `app/bot.py`
- Test: `tests/test_bot.py`

**Interfaces:**
- Consumes: nothing from earlier tasks.
- Produces: `TelegramRelay(client, bot_username: str)` with `on_message: Callable[[str], Awaitable[None]] | None`, `async start() -> None`, `async send(text: str) -> None`, `async stop() -> None`, and `async _emit(raw_text: str | None, has_media: bool) -> None`.

- [ ] **Step 1: Write the failing test**

`tests/test_bot.py`:

```python
import pytest
from app.bot import TelegramRelay

class FakeClient:
    def __init__(self):
        self.sent = []
        self.connected = False
        self.handlers = []
    async def connect(self):
        self.connected = True
    async def disconnect(self):
        self.connected = False
    async def send_message(self, entity, text):
        self.sent.append((entity, text))
    def add_event_handler(self, fn, event):
        self.handlers.append(fn)

@pytest.mark.asyncio
async def test_send_uses_configured_bot():
    client = FakeClient()
    relay = TelegramRelay(client, "@bot")
    await relay.send("hi")
    assert client.sent == [("@bot", "hi")]

@pytest.mark.asyncio
async def test_incoming_text_reaches_callback():
    client = FakeClient()
    relay = TelegramRelay(client, "@bot")
    got = []
    async def on_message(text):
        got.append(text)
    relay.on_message = on_message
    await relay._emit("hello", has_media=False)
    assert got == ["hello"]

@pytest.mark.asyncio
async def test_media_without_text_uses_placeholder():
    relay = TelegramRelay(FakeClient(), "@bot")
    got = []
    async def on_message(text):
        got.append(text)
    relay.on_message = on_message
    await relay._emit(None, has_media=True)
    await relay._emit("", has_media=False)
    assert got == ["[unsupported message]", "[unsupported message]"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_bot.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.bot'`.

- [ ] **Step 3: Implement `app/bot.py`**

`start` calls `client.connect()`, raises `RuntimeError("Telegram session invalid; run python -m app.login")` if `client.is_user_authorized()` is false, then `client.add_event_handler(self._on_message, events.NewMessage(chats=bot_username))`. `_on_message(event)` delegates to `_emit(event.raw_text, bool(event.message.media))`. `_emit` substitutes `"[unsupported message]"` when text is empty and calls `on_message` if set. Import Telethon lazily inside `start` so tests need no network.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_bot.py -v`
Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add app/bot.py tests/test_bot.py
git commit -m "feat: telethon relay wrapper"
```

---

### Task 6: Web app — login, chat page, WebSocket bridge

**Files:**
- Create: `app/main.py`
- Create: `app/templates/login.html`
- Create: `app/templates/chat.html`
- Create: `app/static/app.js`
- Create: `app/static/style.css`
- Test: `tests/test_web.py`

**Interfaces:**
- Consumes: `Settings`/`load_settings` (Task 1), `check_password`/`make_token`/`verify_token` (Task 2), `ChatHistory` (Task 3), `ConnectionManager` (Task 4), `TelegramRelay` (Task 5).
- Produces: `create_app(settings: Settings, relay=None) -> FastAPI`; module-level `app = create_app(load_settings())`.

- [ ] **Step 1: Write the failing test**

`tests/test_web.py`:

```python
import pytest
from fastapi.testclient import TestClient
from config import load_settings
from app.main import create_app

ENV = {
    "BOT_USERNAME": "@bot", "SITE_PASSWORD": "pw", "TG_SESSION": "s",
    "TG_API_ID": "1", "TG_API_HASH": "h", "SECRET_KEY": "secret",
}

class FakeRelay:
    def __init__(self):
        self.on_message = None
        self.sent = []
        self.started = False
    async def start(self): self.started = True
    async def stop(self): self.started = False
    async def send(self, text): self.sent.append(text)

def client_with(fake):
    app = create_app(load_settings(ENV), relay=fake)
    return TestClient(app)

def test_root_shows_login_when_unauthenticated():
    with client_with(FakeRelay()) as c:
        r = c.get("/")
        assert r.status_code == 200
        assert "password" in r.text.lower()

def test_wrong_password_is_rejected():
    with client_with(FakeRelay()) as c:
        r = c.post("/login", data={"password": "wrong"})
        assert r.status_code == 401

def test_login_sets_cookie_and_shows_chat():
    with client_with(FakeRelay()) as c:
        r = c.post("/login", data={"password": "pw"}, follow_redirects=False)
        assert r.status_code == 303
        r = c.get("/")
        assert "Information" in r.text

def test_websocket_requires_cookie():
    with client_with(FakeRelay()) as c:
        with pytest.raises(Exception):
            with c.websocket_connect("/ws") as ws:
                ws.receive_json()

def test_websocket_send_calls_relay_and_echoes():
    fake = FakeRelay()
    with client_with(fake) as c:
        c.post("/login", data={"password": "pw"})
        with c.websocket_connect("/ws") as ws:
            ws.send_json({"type": "send", "text": "hi"})
            first = ws.receive_json()
            assert first["sender"] == "user" and first["text"] == "hi"
            assert fake.sent == ["hi"]

def test_bot_reply_broadcast_reaches_socket():
    fake = FakeRelay()
    with client_with(fake) as c:
        c.post("/login", data={"password": "pw"})
        with c.websocket_connect("/ws") as ws:
            import anyio
            anyio.from_thread.run(fake.on_message, "hello")
            msg = ws.receive_json()
            assert msg["sender"] == "bot" and msg["text"] == "hello"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_web.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.main'`.

- [ ] **Step 3: Implement the app**

`create_app` stores settings, hub, history, and relay on `app.state`, wires `relay.on_message` to an async handler that adds to history and `await hub.broadcast(...)`, and uses a lifespan that starts/stops the relay. Routes: `GET /` (chat template if `verify_token` on the `auth` cookie, else login), `POST /login` (303 + httponly cookie on success, 401 on failure), `GET /logout`, `GET /ws` (close 1008 if auth fails; on connect send `{"type":"history","messages":[...]}`; on `{"type":"send"}` add+broadcast the user message then `await relay.send(text)`). Mount `/static`. Bind address comes from `settings.host`/`settings.port` only when run directly. Templates render messages server-side with `{{ }}`; `app.js` builds message elements with `textContent` and reconnects the socket after 2s on close.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_web.py -v`
Expected: 6 passed.

- [ ] **Step 5: Commit**

```bash
git add app/main.py app/templates app/static tests/test_web.py
git commit -m "feat: web app with login, chat page and websocket bridge"
```

---

### Task 7: One-time Telegram login script

**Files:**
- Create: `app/login.py`

**Interfaces:**
- Consumes: `load_settings` (Task 1).
- Produces: runnable module `python -m app.login` that prints a session string.

- [ ] **Step 1: Implement `app/login.py`**

Use `TelegramClient(StringSession(), api_id, api_hash)`, `client.start()` with interactive `input` for phone/code/2FA, then print `client.session.save()` with a line telling the user to paste it into `TG_SESSION`.

- [ ] **Step 2: Manual verification**

Run: `python -m app.login` with a real `.env`.
Expected: prompts for phone and code, then prints a long session string; no app needs to stay open afterwards.

- [ ] **Step 3: Commit**

```bash
git add app/login.py
git commit -m "feat: one-time telegram session login script"
```

---

### Task 8: Launcher, setup docs, end-to-end check

**Files:**
- Create: `start.ps1`
- Create: `README.md`

**Interfaces:**
- Consumes: everything above.
- Produces: `start.ps1` that runs `uvicorn app.main:app` and `cloudflared tunnel --url http://127.0.0.1:8000` together.

- [ ] **Step 1: Write `start.ps1`**

Start uvicorn as a background job, print the local URL, then run `cloudflared tunnel --url http://127.0.0.1:8000` in the foreground so its public URL prints. Stop both with Ctrl+C.

- [ ] **Step 2: Write `README.md`**

Cover: create venv and install requirements; copy `.env.example` to `.env`; run `python -m app.login` once; install `cloudflared`; disable PC sleep; run `start.ps1`; open the printed URL and log in. Note that swapping the bot is one line in `.env` plus a restart, and that the PC must stay awake.

- [ ] **Step 3: End-to-end manual check**

Run: `start.ps1`, open the trycloudflare URL, log in with the site password, send `hi`.
Expected: the message appears, the bot's reply appears within a few seconds, and reloading the page shows the recent history.

- [ ] **Step 4: Commit**

```bash
git add start.ps1 README.md
git commit -m "feat: launcher, setup docs and e2e check"
```
