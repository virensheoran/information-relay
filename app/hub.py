from __future__ import annotations


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: set = set()

    @property
    def connection_count(self) -> int:
        return len(self._connections)

    async def connect(self, ws) -> None:
        await ws.accept()
        self._connections.add(ws)

    def disconnect(self, ws) -> None:
        self._connections.discard(ws)

    async def broadcast(self, payload: dict) -> None:
        dead = []
        for ws in list(self._connections):
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._connections.discard(ws)
