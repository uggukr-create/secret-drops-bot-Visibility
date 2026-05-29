import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncIterator

from aiogram import Bot
from aiogram.types import Update
from fastapi import FastAPI, Request, Response

from bot import (
    build_dispatcher,
    build_webhook_path,
    build_webhook_url,
    create_supabase_client,
    get_required_env,
    load_dotenv,
)


load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

BOT_TOKEN = get_required_env("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID", "")
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "")
if not ADMIN_ID and not ADMIN_USERNAME:
    raise RuntimeError("Missing ADMIN_ID or ADMIN_USERNAME")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET") or BOT_TOKEN
WEBHOOK_PATH = build_webhook_path(WEBHOOK_SECRET)

bot = Bot(token=BOT_TOKEN)
db = create_supabase_client()
dispatcher = build_dispatcher(bot, db, ADMIN_ID, ADMIN_USERNAME)


def get_public_webhook_base_url() -> str:
    return (
        os.getenv("WEBHOOK_BASE_URL")
        or os.getenv("WEBHOOK_URL")
        or os.getenv("KOYEB_PUBLIC_DOMAIN")
        or ""
    ).strip()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    base_url = get_public_webhook_base_url()
    if base_url:
        if not base_url.startswith("http"):
            base_url = f"https://{base_url}"
        webhook_url = build_webhook_url(base_url, WEBHOOK_PATH)
        await bot.set_webhook(webhook_url)
        logging.info("Telegram webhook set to %s", webhook_url)
    else:
        logging.warning("WEBHOOK_BASE_URL is not set. Telegram webhook was not registered.")

    yield
    await bot.session.close()


app = FastAPI(title="Secret Drops Telegram Bot", lifespan=lifespan)


@app.get("/")
async def root() -> dict[str, str]:
    return {"status": "ok", "service": "secret-drops-bot"}


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post(WEBHOOK_PATH)
async def telegram_webhook(request: Request) -> Response:
    update_data = await request.json()
    update = Update.model_validate(update_data, context={"bot": bot})
    await dispatcher.feed_update(bot, update)
    return Response(status_code=200)
