import asyncio
import csv
import logging
import os
import re
import tempfile
from datetime import datetime, timezone
from typing import Any, Optional

try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv() -> None:
        return None


WELCOME_TEXT = """👟 Привіт! Ти потрапив до закритого клубу знижок.

Тут немає спаму. Тільки:
🔥 Ліквідації залишків
💰 Мінімальні ціни на останні пари
🆕 Нові моделі раніше за всіх

Це приватний канал — посилання не публікується ніде у відкритому доступі.

👇 Як тебе звати?"""

PINNED_CHANNEL_MESSAGE = """📌 ЯК ЦЕ ПРАЦЮЄ

💰 Тут публікуємо тільки реальні знижки для VIP клієнтів
⚡️ Залишки по 1-2 пари — зникають швидко
🔕 Без спаму — 3-4 пости на тиждень максимум

Побачив — бери. Чекати не варто 😉"""


def normalize_email(email: str) -> str:
    return email.strip().lower()


def is_valid_email(email: str) -> bool:
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", normalize_email(email)))


def is_admin(chat_id: int, admin_id: Optional[str]) -> bool:
    try:
        return int(admin_id or "0") == chat_id
    except ValueError:
        return False


def is_admin_user(
    chat_id: int,
    username: Optional[str],
    admin_id: Optional[str],
    admin_username: Optional[str],
) -> bool:
    if is_admin(chat_id, admin_id):
        return True

    clean_username = (username or "").lower().lstrip("@")
    clean_admin_username = (admin_username or "").lower().lstrip("@")
    return bool(clean_username and clean_admin_username and clean_username == clean_admin_username)


def build_promo_message(code: str) -> str:
    clean_code = code.strip()
    return f"🔥 Твій секретний промокод: {clean_code}\n\nВикористай його, поки пропозиція активна."


def build_webhook_path(secret: str) -> str:
    safe_secret = re.sub(r"[^A-Za-z0-9_-]", "-", secret.strip())
    return f"/webhook/{safe_secret}"


def build_webhook_url(base_url: str, path: str) -> str:
    return f"{base_url.rstrip('/')}/{path.lstrip('/')}"


def text_is_command(text: Optional[str], command: str) -> bool:
    if not text:
        return False

    first_part = text.strip().split(maxsplit=1)[0]
    if not first_part.startswith("/"):
        return False

    command_name = first_part[1:].split("@", 1)[0]
    return command_name == command


def extract_command_args(text: Optional[str], command: str) -> str:
    if not text_is_command(text, command):
        return ""

    parts = (text or "").strip().split(maxsplit=1)
    return parts[1].strip() if len(parts) > 1 else ""


def get_required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def create_supabase_client() -> Any:
    from supabase import create_client

    return create_client(get_required_env("SUPABASE_URL"), get_required_env("SUPABASE_KEY"))


def get_user(db: Any, chat_id: int) -> Optional[dict[str, Any]]:
    result = db.table("users").select("*").eq("chat_id", chat_id).limit(1).execute()
    return result.data[0] if result.data else None


def upsert_user(db: Any, payload: dict[str, Any]) -> None:
    db.table("users").upsert(payload, on_conflict="chat_id").execute()


def deactivate_user(db: Any, chat_id: int) -> None:
    db.table("users").update({"active": False}).eq("chat_id", chat_id).execute()


def get_active_users(db: Any) -> list[dict[str, Any]]:
    result = db.table("users").select("*").eq("active", True).execute()
    return result.data or []


def build_channel_link() -> str:
    return os.getenv("CHANNEL_LINK") or os.getenv("CHANNEL_ID") or "Додай CHANNEL_LINK у змінні середовища"


def registration_step_for_user(user: Optional[dict[str, Any]]) -> str:
    if not user or not (user.get("name") or "").strip():
        return "needs_name"
    if not (user.get("email") or "").strip():
        return "needs_email"
    return "complete"


def build_join_channel_button_data(channel_link: str) -> Optional[dict[str, str]]:
    clean_link = channel_link.strip()
    if not clean_link.startswith(("https://", "http://")):
        return None
    return {"text": "🔐 Вступити в канал", "url": clean_link}


def export_users_to_csv(users: list[dict[str, Any]]) -> str:
    fd, path = tempfile.mkstemp(prefix="secret_drops_users_", suffix=".csv")
    columns = ["id", "chat_id", "name", "email", "username", "created_at", "active"]

    with os.fdopen(fd, "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=columns)
        writer.writeheader()
        for user in users:
            writer.writerow({column: user.get(column, "") for column in columns})

    return path


async def send_broadcast(bot: Any, users: list[dict[str, Any]], text: str) -> tuple[int, int]:
    sent = 0
    failed = 0

    for user in users:
        chat_id = user.get("chat_id")
        try:
            await bot.send_message(chat_id=chat_id, text=text)
            sent += 1
            logging.info("Broadcast delivered to chat_id=%s", chat_id)
        except Exception as error:
            failed += 1
            logging.warning("Broadcast failed for chat_id=%s: %s", chat_id, error)
        await asyncio.sleep(0.1)

    return sent, failed


def build_dispatcher(bot: Any, db: Any, admin_id: str, admin_username: str = "") -> Any:
    from aiogram import Dispatcher, F, Router
    from aiogram.filters import Command
    from aiogram.fsm.context import FSMContext
    from aiogram.fsm.state import State, StatesGroup
    from aiogram.fsm.storage.memory import MemoryStorage
    from aiogram.types import FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup, Message

    dp = Dispatcher(storage=MemoryStorage())
    router = Router()

    class Registration(StatesGroup):
        name = State()
        email = State()

    def admin_only(message: Message) -> bool:
        return bool(
            message.from_user
            and is_admin_user(message.from_user.id, message.from_user.username, admin_id, admin_username)
        )

    def join_channel_keyboard() -> Optional[InlineKeyboardMarkup]:
        button_data = build_join_channel_button_data(build_channel_link())
        if not button_data:
            return None
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text=button_data["text"], url=button_data["url"])]
            ]
        )

    @router.message(Command("start"))
    async def start(message: Message, state: FSMContext) -> None:
        if not message.from_user:
            return

        existing_user = get_user(db, message.from_user.id)
        registration_step = registration_step_for_user(existing_user)
        if existing_user and existing_user.get("active") and registration_step == "complete":
            await message.answer(
                f"✅ {existing_user.get('name') or 'Друже'}, ти вже в списку Secret Drops!\n"
                f"Ось твоє посилання на закритий канал 👇\n{build_channel_link()}",
                reply_markup=join_channel_keyboard(),
            )
            return

        if registration_step == "needs_email":
            await state.set_state(Registration.email)
            await message.answer("Ти вже вказав ім'я. Тепер напиши свій email 👇")
            return

        upsert_user(
            db,
            {
                "chat_id": message.from_user.id,
                "username": message.from_user.username,
                "active": True,
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
        )
        await state.set_state(Registration.name)
        await message.answer(WELCOME_TEXT)

    async def save_name_value(message: Message, state: Optional[FSMContext]) -> None:
        if not message.from_user:
            return

        name = message.text.strip()
        if len(name) < 2:
            await message.answer("Напиши, будь ласка, ім'я від 2 символів.")
            return

        if state:
            await state.update_data(name=name)
        upsert_user(
            db,
            {
                "chat_id": message.from_user.id,
                "name": name,
                "username": message.from_user.username,
                "active": True,
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
        )
        if state:
            await state.set_state(Registration.email)
        await message.answer("Супер. Тепер напиши свій email 👇")

    @router.message(Registration.name, F.text)
    async def save_name(message: Message, state: FSMContext) -> None:
        await save_name_value(message, state)

    async def save_email_value(message: Message, state: Optional[FSMContext]) -> None:
        if not message.from_user:
            return

        email = normalize_email(message.text)
        if not is_valid_email(email):
            await message.answer("Схоже, email написаний з помилкою. Спробуй ще раз 👇")
            return

        data = await state.get_data() if state else {}
        existing_user = get_user(db, message.from_user.id)
        name = data.get("name") or (existing_user or {}).get("name") or "Друже"
        upsert_user(
            db,
            {
                "chat_id": message.from_user.id,
                "name": name,
                "email": email,
                "username": message.from_user.username,
                "active": True,
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
        )
        if state:
            await state.clear()

        await message.answer(
            f"✅ {name}, ти в списку Secret Drops!\n"
            "Ось твоє посилання на закритий канал 👇\n"
            f"{build_channel_link()}\n"
            "Перша знижка вже чекає тебе там 🔥",
            reply_markup=join_channel_keyboard(),
        )

    @router.message(Registration.email, F.text)
    async def save_email(message: Message, state: FSMContext) -> None:
        await save_email_value(message, state)

    async def unsubscribe(message: Message, state: FSMContext) -> None:
        if not message.from_user:
            return
        deactivate_user(db, message.from_user.id)
        await state.clear()
        await message.answer("Готово, я видалив тебе з активної бази розсилки.")

    async def list_users(message: Message) -> None:
        if not admin_only(message):
            return
        users = get_active_users(db)
        await message.answer(f"Активних підписників: {len(users)}")

    async def broadcast(message: Message) -> None:
        if not admin_only(message):
            return
        text = extract_command_args(message.text, "розсилка")
        if not text:
            await message.answer("Формат: /розсилка текст повідомлення")
            return

        await message.answer("Починаю розсилку...")
        sent, failed = await send_broadcast(bot, get_active_users(db), text)
        await message.answer(f"Готово. Надіслано: {sent}. Помилок: {failed}.")

    async def promo(message: Message) -> None:
        if not admin_only(message):
            return
        code = extract_command_args(message.text, "промокод")
        if not code:
            await message.answer("Формат: /промокод SECRET20")
            return

        await message.answer("Розсилаю промокод...")
        sent, failed = await send_broadcast(bot, get_active_users(db), build_promo_message(code))
        await message.answer(f"Готово. Надіслано: {sent}. Помилок: {failed}.")

    async def export(message: Message) -> None:
        if not admin_only(message):
            return

        path = export_users_to_csv(get_active_users(db))
        try:
            await message.answer_document(FSInputFile(path), caption="Експорт активних підписників")
        finally:
            try:
                os.remove(path)
            except OSError:
                logging.warning("Could not remove temporary export file: %s", path)

    @router.message(Command("pin"))
    async def pinned_text(message: Message) -> None:
        if not admin_only(message):
            return
        await message.answer(PINNED_CHANNEL_MESSAGE)

    @router.message(F.text.startswith("/"))
    async def slash_commands(message: Message, state: FSMContext) -> None:
        if text_is_command(message.text, "відписатись"):
            await unsubscribe(message, state)
            return
        if text_is_command(message.text, "список"):
            await list_users(message)
            return
        if text_is_command(message.text, "розсилка"):
            await broadcast(message)
            return
        if text_is_command(message.text, "промокод"):
            await promo(message)
            return
        if text_is_command(message.text, "експорт"):
            await export(message)
            return
        await message.answer("Невідома команда. Напиши /start, щоб пройти реєстрацію.")

    @router.message()
    async def fallback(message: Message, state: FSMContext) -> None:
        if message.from_user and message.text:
            existing_user = get_user(db, message.from_user.id)
            registration_step = registration_step_for_user(existing_user)
            if registration_step == "needs_name":
                await save_name_value(message, state=None)
                return
            if registration_step == "needs_email":
                await save_email_value(message, state=None)
                return
        await message.answer("Напиши /start, щоб пройти реєстрацію.")

    dp.include_router(router)
    return dp


async def main() -> None:
    load_dotenv()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    from aiogram import Bot

    token = get_required_env("BOT_TOKEN")
    admin_id = os.getenv("ADMIN_ID", "")
    admin_username = os.getenv("ADMIN_USERNAME", "")
    if not admin_id and not admin_username:
        raise RuntimeError("Missing ADMIN_ID or ADMIN_USERNAME")
    db = create_supabase_client()

    bot = Bot(token=token)
    dp = build_dispatcher(bot, db, admin_id, admin_username)
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
