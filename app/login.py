from __future__ import annotations

import asyncio

from telethon import TelegramClient
from telethon.sessions import StringSession

from config import load_settings


async def main() -> None:
    settings = load_settings()
    async with TelegramClient(
        StringSession(), settings.tg_api_id, settings.tg_api_hash
    ) as client:
        await client.start()
        me = await client.get_me()
        print("")
        print("=" * 60)
        print("Paste this into TG_SESSION in .env:")
        print("")
        print(client.session.save())
        print("=" * 60)
        print(f"Logged in as {me.first_name} (@{me.username})")
        print("You can close this window and your Telegram app now.")


if __name__ == "__main__":
    asyncio.run(main())
