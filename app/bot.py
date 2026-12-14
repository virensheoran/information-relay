from __future__ import annotations

from typing import Awaitable, Callable

PLACEHOLDER = "[unsupported message]"


class TelegramRelay:
    def __init__(self, client, bot_username: str):
        self.client = client
        self.bot_username = bot_username
        self.on_message: Callable[[str], Awaitable[None]] | None = None

    async def start(self) -> None:
        try:
            await self.client.connect()
        except Exception as exc:
            raise RuntimeError(
                f"Telegram connection failed ({exc}); if the session was revoked, "
                "run python -m app.login"
            ) from exc
        if not await self.client.is_user_authorized():
            raise RuntimeError("Telegram session invalid; run python -m app.login")
        from telethon import events

        self.client.add_event_handler(
            self._on_new_message, events.NewMessage(chats=self.bot_username)
        )

    async def stop(self) -> None:
        await self.client.disconnect()

    async def send(self, text: str) -> None:
        await self.client.send_message(self.bot_username, text)

    async def _on_new_message(self, event) -> None:
        await self._emit(event.raw_text, bool(event.message.media))

    async def _emit(self, raw_text: str | None, has_media: bool) -> None:
        text = (raw_text or "").strip()
        if not text:
            text = PLACEHOLDER
        if self.on_message is not None:
            await self.on_message(text)
