import pytest
from fastapi.testclient import TestClient

from app.history import ChatHistory
from app.main import create_app, make_relay_handler
from config import load_settings

ENV = {
    "BOT_USERNAME": "@bot",
    "SITE_PASSWORD": "pw",
    "TG_SESSION": "s",
    "TG_API_ID": "1",
    "TG_API_HASH": "h",
    "SECRET_KEY": "secret",
}


class FakeRelay:
    def __init__(self):
        self.on_message = None
        self.sent = []
        self.started = False

    async def start(self):
        self.started = True

    async def stop(self):
        self.started = False

    async def send(self, text):
        self.sent.append(text)


class FailingRelay(FakeRelay):
    async def send(self, text):
        raise RuntimeError("telegram offline")


class FakeHub:
    def __init__(self):
        self.payloads = []

    async def broadcast(self, payload):
        self.payloads.append(payload)


def client_with(relay):
    app = create_app(load_settings(ENV), relay=relay)
    return TestClient(app)


async def test_relay_handler_adds_history_and_broadcasts():
    history = ChatHistory()
    hub = FakeHub()
    handler = make_relay_handler(history, hub)
    await handler("hello")
    assert history.recent()[0].sender == "bot"
    assert history.recent()[0].text == "hello"
    assert hub.payloads[0]["sender"] == "bot"
    assert hub.payloads[0]["text"] == "hello"


def test_app_wires_relay_callback():
    fake = FakeRelay()
    with client_with(fake):
        assert fake.on_message is not None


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


def test_send_failure_reports_error_and_keeps_socket():
    with client_with(FailingRelay()) as c:
        c.post("/login", data={"password": "pw"})
        with c.websocket_connect("/ws") as ws:
            ws.receive_json()
            ws.send_json({"type": "send", "text": "hi"})
            err = ws.receive_json()
            assert err["type"] == "error"
            assert "offline" in err["text"]
            ws.send_json({"type": "send", "text": "again"})
            assert ws.receive_json()["type"] == "error"
        with c.websocket_connect("/ws") as ws2:
            history = ws2.receive_json()
            assert [m["text"] for m in history["messages"]] == []


def test_invalid_session_gives_clear_error():
    env = dict(ENV)
    env["TG_SESSION"] = "garbage"
    with pytest.raises(RuntimeError, match="TG_SESSION"):
        with TestClient(create_app(load_settings(env))):
            pass


def test_websocket_send_calls_relay_and_echoes():
    fake = FakeRelay()
    with client_with(fake) as c:
        c.post("/login", data={"password": "pw"})
        with c.websocket_connect("/ws") as ws:
            history = ws.receive_json()
            assert history["type"] == "history"
            ws.send_json({"type": "send", "text": "hi"})
            first = ws.receive_json()
            assert first["sender"] == "user" and first["text"] == "hi"
            assert fake.sent == ["hi"]
