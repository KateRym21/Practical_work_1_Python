
from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from keyboards import main_keyboard

router = Router()


@router.message(CommandStart())
async def start_handler(message: Message):
    await message.answer(
        "Привіт! 👋\n\n"
        "Я бот для пошуку фільмів та книг.\n\n"
        "Що я вмію:\n"
        "🎬 Шукати фільми\n"
        "📚 Шукати книги\n"
        "⭐ Зберігати переглянуте та прочитане\n"
        "❤️ Створювати список бажань\n\n"
        "Обирай потрібний розділ:",
        reply_markup=main_keyboard()
    )
