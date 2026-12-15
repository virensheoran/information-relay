from __future__ import annotations

from typing import Any, Awaitable, Callable

PLACEHOLDER = "[unsupported message]"


def _encode_buttons(message) -> list[list[dict[str, Any]]] | None:
    buttons = getattr(message, "buttons", None)
    if not buttons:
        return None
    rows: list[list[dict[str, Any]]] = []
    for r, row in enumerate(buttons):
        out: list[dict[str, Any]] = []
        for c, button in enumerate(row):
            text = getattr(button, "text", "") or "..."
            entry: dict[str, Any] = {"text": text, "r": r, "c": c}
            url = getattr(button, "url", None)
            if url:
                entry["url"] = url
            out.append(entry)
        if out:
            rows.append(out)
    return rows or None


class TelegramRelay:
    def __init__(self, client, bot_username: str):
        self.client = client
        self.bot_username = bot_username
        self.on_message: Callable[[str, int | None, list[list[dict[str, Any]]] | None], Awaitable[None]] | None = None
        self._auto_start = False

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
        self._bot_entity = await self.client.get_entity(self.bot_username)
        from telethon import events

        self.client.add_event_handler(
            self._on_new_message, events.NewMessage(incoming=True)
        )
        self.client.add_event_handler(
            self._on_message_edited, events.MessageEdited(incoming=True)
        )

    async def stop(self) -> None:
        await self.client.disconnect()

    async def send(self, text: str) -> None:
        if text.strip().lower().startswith("/start"):
            self._auto_start = True
        await self.client.send_message(self.bot_username, text)

    async def click(self, message_id: int, row: int, col: int) -> str | None:
        message = await self.client.get_messages(self.bot_username, ids=message_id)
        if message is None:
            raise RuntimeError("Message not found")
        result = await message.click(row, col)
        # Safety net: some bots respond in ways the event handler misses.
        # Pull the latest bot message and emit it if we haven't seen it.
        try:
            latest = await self.client.get_messages(self.bot_username, limit=1)
            if latest:
                msg = latest[0] if isinstance(latest, list) else latest
                if msg and not getattr(msg, "out", False):
                    buttons = _encode_buttons(msg)
                    await self._emit(msg.raw_text, bool(msg.message.media), msg.id, buttons)
        except Exception:
            pass
        if isinstance(result, str):
            return result
        msg = getattr(result, "message", None)
        if isinstance(msg, str) and msg.strip():
            return msg
        return None

    async def _is_from_bot(self, event) -> bool:
        sender = await event.get_sender()
        sender_id = getattr(sender, "id", None)
        bot_id = getattr(getattr(self, "_bot_entity", None), "id", None)
        return bot_id is not None and sender_id == bot_id

    def _first_clickable(self, buttons):
        for row in buttons or []:
            for btn in row:
                if "url" not in btn:
                    return btn
        return None

    async def _on_new_message(self, event) -> None:
        if not await self._is_from_bot(event):
            return
        buttons = _encode_buttons(event.message)
        if self._auto_start:
            btn = self._first_clickable(buttons)
            if btn:
                self._auto_start = False
                try:
                    await event.message.click(btn["r"], btn["c"])
                except Exception:
                    # Fall back to showing the menu so the user can click manually.
                    await self._emit(event.raw_text, bool(event.message.media), event.message.id, buttons)
                return
            # Suppress intermediate /start messages (e.g. entry banner) until the menu arrives.
            return
        await self._emit(event.raw_text, bool(event.message.media), event.message.id, buttons)

    async def _on_message_edited(self, event) -> None:
        if not await self._is_from_bot(event):
            return
        buttons = _encode_buttons(event.message)
        if self._auto_start:
            # Ignore edits during auto-start; the real menu will arrive as a message.
            return
        await self._emit(event.raw_text, bool(event.message.media), event.message.id, buttons)

    async def _emit(
        self,
        raw_text: str | None,
        has_media: bool,
        message_id: int | None = None,
        buttons: list[list[dict[str, Any]]] | None = None,
    ) -> None:
        text = (raw_text or "").strip()
        if not text:
            text = PLACEHOLDER
        if self.on_message is not None:
            await self.on_message(text, message_id, buttons)
