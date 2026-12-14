from __future__ import annotations

import asyncio
import os
from typing import Mapping

from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.sessions import StringSession


def read_api_credentials(env: Mapping[str, str]) -> tuple[int, str]:
    api_id = env.get("TG_API_ID")
    api_hash = env.get("TG_API_HASH")
    if not api_id or not api_hash:
        raise SystemExit("Set TG_API_ID and TG_API_HASH in .env first.")
    return int(api_id), api_hash


async def main() -> None:
    load_dotenv()
    api_id, api_hash = read_api_credentials(os.environ)

    async with TelegramClient(StringSession(), api_id, api_hash) as client:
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
