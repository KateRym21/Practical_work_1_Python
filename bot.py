
import asyncio
import logging

from aiogram import Bot, Dispatcher

from config import BOT_TOKEN
from database import init

from handlers import start, movies, books, library


async def main():
    logging.basicConfig(level=logging.INFO)

    # Ініціалізація бази даних
    init()

    # Створення бота
    bot = Bot(token=BOT_TOKEN)

    # Створення диспетчера
    dp = Dispatcher()

    # Підключення роутерів
    dp.include_router(start.router)
    dp.include_router(movies.router)
    dp.include_router(books.router)
    dp.include_router(library.router)

    logging.info("Бот запущено!")

    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
