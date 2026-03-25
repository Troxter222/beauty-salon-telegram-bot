import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def parse_int_list(raw_value: str | None) -> tuple[int, ...]:
    if not raw_value:
        return ()

    result: list[int] = []
    for chunk in raw_value.split(","):
        item = chunk.strip()
        if item:
            result.append(int(item))
    return tuple(result)


@dataclass(frozen=True)
class Config:
    bot_token: str
    database_url: str
    admin_ids: tuple[int, ...]
    admin_chat_ids: tuple[int, ...]
    manager_contact: str
    salon_name: str


def load_config() -> Config:
    bot_token = os.getenv("BOT_TOKEN", "").strip()
    if not bot_token:
        raise ValueError("BOT_TOKEN is not set. Create a .env file from .env.example.")

    admin_ids = parse_int_list(os.getenv("ADMIN_IDS"))
    admin_chat_ids = parse_int_list(os.getenv("ADMIN_CHAT_IDS")) or admin_ids

    return Config(
        bot_token=bot_token,
        database_url=os.getenv("DATABASE_URL", "sqlite+aiosqlite:///beauty_salon.db").strip(),
        admin_ids=admin_ids,
        admin_chat_ids=admin_chat_ids,
        manager_contact=os.getenv("MANAGER_CONTACT", "@username").strip(),
        salon_name=os.getenv("SALON_NAME", "Beauty Studio").strip(),
    )
