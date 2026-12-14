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


async def test_send_uses_configured_bot():
    client = FakeClient()
    relay = TelegramRelay(client, "@bot")
    await relay.send("hi")
    assert client.sent == [("@bot", "hi")]


async def test_incoming_text_reaches_callback():
    client = FakeClient()
    relay = TelegramRelay(client, "@bot")
    got = []

    async def on_message(text):
        got.append(text)

    relay.on_message = on_message
    await relay._emit("hello", has_media=False)
    assert got == ["hello"]


async def test_media_without_text_uses_placeholder():
    relay = TelegramRelay(FakeClient(), "@bot")
    got = []

    async def on_message(text):
        got.append(text)

    relay.on_message = on_message
    await relay._emit(None, has_media=True)
    await relay._emit("", has_media=False)
    assert got == ["[unsupported message]", "[unsupported message]"]
