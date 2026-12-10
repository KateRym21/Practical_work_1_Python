import asyncio
import logging
import os
import sys

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message
from dotenv import load_dotenv

dp = Dispatcher()


@dp.message(CommandStart())
async def start_handler(message: Message) -> None:
    """Відповідає на команду /start."""
    await message.answer("Привіт! Я ехо-бот. Напиши щось, і я повторю.")


@dp.message()
async def echo_handler(message: Message) -> None:
    """Повторює будь-яке повідомлення: текст, фото, стікер тощо."""
    try:
        await message.send_copy(chat_id=message.chat.id)
    except TypeError:
        await message.answer("Такий тип повідомлення я повторити не можу.")


async def main() -> None:
    load_dotenv()  # читає змінні з файлу .env
    token = os.getenv("BOT_TOKEN")
    if not token:
        sys.exit("Не знайдено BOT_TOKEN. Створіть файл .env за зразком .env.example")

    bot = Bot(token=token)
    await dp.start_polling(bot)


if __name__ == "__main__":  # точка входу
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
