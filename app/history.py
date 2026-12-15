from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ChatMessage:
    sender: str
    text: str
    ts: float
    id: int | None = None
    buttons: list[list[dict[str, Any]]] | None = None

    def to_dict(self) -> dict:
        data: dict[str, Any] = {"sender": self.sender, "text": self.text, "ts": self.ts}
        if self.id is not None:
            data["id"] = self.id
        if self.buttons:
            data["buttons"] = self.buttons
        return data


class ChatHistory:
    def __init__(self, limit: int = 50):
        self._items: deque[ChatMessage] = deque(maxlen=limit)

    def add(
        self,
        sender: str,
        text: str,
        ts: float | None = None,
        *,
        id: int | None = None,
        buttons: list[list[dict[str, Any]]] | None = None,
    ) -> ChatMessage:
        message = ChatMessage(
            sender,
            text,
            time.time() if ts is None else ts,
            id=id,
            buttons=buttons,
        )
        self._items.append(message)
        return message

    def recent(self) -> list[ChatMessage]:
        return list(self._items)

    def clear(self) -> None:
        self._items.clear()
