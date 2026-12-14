from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class ChatMessage:
    sender: str
    text: str
    ts: float

    def to_dict(self) -> dict:
        return {"sender": self.sender, "text": self.text, "ts": self.ts}


class ChatHistory:
    def __init__(self, limit: int = 50):
        self._items: deque[ChatMessage] = deque(maxlen=limit)

    def add(self, sender: str, text: str, ts: float | None = None) -> ChatMessage:
        message = ChatMessage(sender, text, time.time() if ts is None else ts)
        self._items.append(message)
        return message

    def recent(self) -> list[ChatMessage]:
        return list(self._items)
