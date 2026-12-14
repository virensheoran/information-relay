from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping

REQUIRED = (
    "BOT_USERNAME",
    "SITE_PASSWORD",
    "TG_SESSION",
    "TG_API_ID",
    "TG_API_HASH",
    "SECRET_KEY",
)


@dataclass(frozen=True)
class Settings:
    bot_username: str
    site_password: str
    tg_session: str
    tg_api_id: int
    tg_api_hash: str
    secret_key: str
    host: str = "127.0.0.1"
    port: int = 8000


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    if env is None:
        from dotenv import load_dotenv

        load_dotenv()
        env = os.environ

    values: dict[str, str] = {}
    for key in REQUIRED:
        value = env.get(key)
        if not value:
            raise ValueError(f"Missing required setting: {key}")
        values[key] = value

    return Settings(
        bot_username=values["BOT_USERNAME"],
        site_password=values["SITE_PASSWORD"],
        tg_session=values["TG_SESSION"],
        tg_api_id=int(values["TG_API_ID"]),
        tg_api_hash=values["TG_API_HASH"],
        secret_key=values["SECRET_KEY"],
        host=env.get("HOST", "127.0.0.1"),
        port=int(env.get("PORT", "8000")),
    )
