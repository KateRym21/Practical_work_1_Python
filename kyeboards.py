
from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton
)


def main_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="🎬 Фільми"),
                KeyboardButton(text="📚 Книги")
            ],
            [
                KeyboardButton(text="⭐ Моя бібліотека"),
                KeyboardButton(text="❤️ Мій список бажань")
            ]
        ],
        resize_keyboard=True
    )
