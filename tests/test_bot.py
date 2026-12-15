import pytest

from app.bot import TelegramRelay


class FakeClient:
    def __init__(self):
        self.sent = []
        self.connected = False
        self.handlers = []
        self.authorized = True
        self.connect_error = None

    async def is_user_authorized(self):
        return self.authorized

    async def connect(self):
        if self.connect_error is not None:
            raise self.connect_error
        self.connected = True

    async def disconnect(self):
        self.connected = False

    async def send_message(self, entity, text):
        self.sent.append((entity, text))

    def add_event_handler(self, fn, event):
        self.handlers.append(fn)


async def test_send_uses_configured_bot():
    client = FakeClient()
    relay = TelegramRelay(client, "@bot")
    await relay.send("hi")
    assert client.sent == [("@bot", "hi")]


async def test_incoming_text_reaches_callback():
    client = FakeClient()
    relay = TelegramRelay(client, "@bot")
    got = []

    async def on_message(text, message_id=None, buttons=None):
        got.append((text, message_id, buttons))

    relay.on_message = on_message
    await relay._emit("hello", has_media=False, message_id=42, buttons=[[{"text": "A", "r": 0, "c": 0}]])
    assert got == [("hello", 42, [[{"text": "A", "r": 0, "c": 0}]])]


async def test_start_raises_when_not_authorized():
    client = FakeClient()
    client.authorized = False
    relay = TelegramRelay(client, "@bot")
    with pytest.raises(RuntimeError, match="app.login"):
        await relay.start()


async def test_start_wraps_connect_error():
    client = FakeClient()
    client.connect_error = RuntimeError("AuthKeyUnregistered")
    relay = TelegramRelay(client, "@bot")
    with pytest.raises(RuntimeError, match="app.login"):
        await relay.start()


async def test_media_without_text_uses_placeholder():
    relay = TelegramRelay(FakeClient(), "@bot")
    got = []

    async def on_message(text, message_id=None, buttons=None):
        got.append(text)

    relay.on_message = on_message
    await relay._emit(None, has_media=True)
    await relay._emit("", has_media=False)
    assert got == ["[unsupported message]", "[unsupported message]"]
