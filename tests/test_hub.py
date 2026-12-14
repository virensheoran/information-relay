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


async def test_broadcast_drops_dead_socket():
    hub = ConnectionManager()
    a, b = FakeWS(), FakeWS()
    await hub.connect(a)
    await hub.connect(b)
    b.alive = False
    await hub.broadcast({"x": 1})
    assert hub.connection_count == 1
    assert a.sent == [{"x": 1}]
