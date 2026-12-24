import asyncio
import logging
import os
import re
from typing import Optional

import aiohttp
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, ReplyKeyboardRemove
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"].strip()
API_URL = os.environ.get("RAG_API_URL", "http://127.0.0.1:8000").strip().rstrip("/")
SERVER_KEY = os.environ["RAG_SERVER_KEY"].strip()


def parse_owner_chat_id() -> Optional[int]:
    raw = os.getenv("OWNER_CHAT_ID", "").strip()
    if not raw:
        return None
    if raw.lstrip("-").isdigit():
        return int(raw)
    logging.warning("OWNER_CHAT_ID is not a valid integer (%r); ignoring it.", raw)
    return None


OWNER_CHAT_ID = parse_owner_chat_id()


class Booking(StatesGroup):
    service = State()
    when = State()
    name = State()
    phone = State()


def clean(text: str) -> str:
    """Telegram shows plain text: drop markdown bold and [1] style citations."""
    text = text.replace("**", "")
    text = re.sub(r"\s*\[\d+(?:\s*,\s*\d+)*\]", "", text)
    return text.strip()


async def ask_backend(question: str) -> str:
    timeout = aiohttp.ClientTimeout(total=90)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(
                f"{API_URL}/ask",
                json={"question": question[:500]},
                headers={"X-Server-Key": SERVER_KEY},
            ) as resp:
                if resp.status == 429:
                    return "Too many questions, please try again in a minute."
                try:
                    data = await resp.json()
                except Exception:
                    data = await resp.text()
                if resp.status != 200:
                    logging.error("backend %s: %s", resp.status, data)
                    return "Sorry, I can't answer right now. Please try again later."
                answer = (data.get("answer") if isinstance(data, dict) else "") or ""
                return clean(answer) or "Sorry, I couldn't find an answer."
    except Exception:
        logging.exception("backend call failed")
        return "Sorry, I can't answer right now. Please try again later."


def build_dispatcher() -> Dispatcher:
    dp = Dispatcher()

    @dp.message(CommandStart())
    async def start(message: Message):
        await message.answer(
            "Hi! I can answer questions about the clinic: opening hours, prices, payments.\n"
            "Just type your question, or send /book to request an appointment."
        )

    @dp.message(Command("id"))
    async def show_id(message: Message):
        await message.answer(f"Chat id: {message.chat.id}")

    @dp.message(Command("cancel"))
    async def cancel(message: Message, state: FSMContext):
        await state.clear()
        await message.answer(
            "Cancelled. Ask me anything or send /book.",
            reply_markup=ReplyKeyboardRemove(),
        )

    @dp.message(Command("book"))
    async def book_start(message: Message, state: FSMContext):
        await state.set_state(Booking.service)
        await message.answer(
            "Let's request an appointment. Which service do you need? "
            "(for example: check-up, cleaning, whitening)\n/cancel to stop."
        )

    @dp.message(Booking.service, F.text)
    async def book_service(message: Message, state: FSMContext):
        await state.update_data(service=(message.text or "").strip()[:100])
        await state.set_state(Booking.when)
        await message.answer("When would you like to come? (day and time)")

    @dp.message(Booking.when, F.text)
    async def book_when(message: Message, state: FSMContext):
        await state.update_data(when=(message.text or "").strip()[:100])
        await state.set_state(Booking.name)
        await message.answer("Your name?")

    @dp.message(Booking.name, F.text)
    async def book_name(message: Message, state: FSMContext):
        await state.update_data(name=(message.text or "").strip()[:100])
        await state.set_state(Booking.phone)
        await message.answer(
            "Your phone number? We use it only to confirm your appointment."
        )

    @dp.message(Booking.phone, F.text)
    async def book_phone(message: Message, state: FSMContext, bot: Bot):
        await state.update_data(phone=(message.text or "").strip()[:40])
        data = await state.get_data()
        await state.clear()

        user = message.from_user
        username = f"@{user.username}" if user and user.username else "no username"
        text = (
            "New appointment request\n"
            f"Service: {data.get('service')}\n"
            f"When: {data.get('when')}\n"
            f"Name: {data.get('name')}\n"
            f"Phone: {data.get('phone')}\n"
            f"Telegram: {username}"
        )
        if OWNER_CHAT_ID is not None:
            try:
                await bot.send_message(OWNER_CHAT_ID, text)
            except Exception:
                logging.exception("could not notify the owner")
        else:
            logging.warning("OWNER_CHAT_ID is not set, request:\n%s", text)

        await message.answer(
            "Thank you! Your request was sent. The clinic will contact you to confirm."
        )

    @dp.message(StateFilter(None), F.text, ~F.text.startswith("/"))
    async def answer_question(message: Message, bot: Bot):
        await bot.send_chat_action(message.chat.id, "typing")
        await message.answer(await ask_backend(message.text or ""))

    return dp


async def main() -> None:
    bot = Bot(BOT_TOKEN)
    dp = build_dispatcher()
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(main())
    finally:
        loop.close()