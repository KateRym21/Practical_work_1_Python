
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message

from database import (
    add_want,
    mark_done,
    get_list
)

router = Router()


@router.message(Command("want_movie", "want_book"))
async def add_to_want(message: Message):
    parts = message.text.split(maxsplit=2)

    if len(parts) < 3:
        await message.answer(
            "Формат:\n"
            "/want_movie ID Назва\n"
            "/want_book ID Назва"
        )
        return

    command = parts[0].split("@")[0]
    kind = "movie" if command == "/want_movie" else "book"

    ext_id = parts[1]
    title = parts[2]

    add_want(
        message.from_user.id,
        kind,
        ext_id,
        title
    )

    await message.answer(
        f"❤️ «{title}» додано до списку бажань!"
    )


@router.message(Command("done_movie", "done_book"))
async def mark_as_done(message: Message):
    parts = message.text.split(maxsplit=3)

    if len(parts) < 4:
        await message.answer(
            "Формат:\n"
            "/done_movie ID Оцінка Назва\n"
            "/done_book ID Оцінка Назва\n\n"
            "Оцінка від 1 до 10."
        )
        return

    command = parts[0].split("@")[0]
    kind = "movie" if command == "/done_movie" else "book"

    ext_id = parts[1]

    try:
        rating = int(parts[2])
        if not 1 <= rating <= 10:
            raise ValueError
    except ValueError:
        await message.answer("Оцінка має бути від 1 до 10.")
        return

    title = parts[3]

    mark_done(
        message.from_user.id,
        kind,
        ext_id,
        title,
        rating
    )

    await message.answer(
        f"⭐ «{title}» збережено з оцінкою {rating}/10!"
    )


@router.message(Command("want"))
@router.message(F.text == "❤️ Мій список бажань")
async def show_want(message: Message):
    items = get_list(message.from_user.id, "want")

    if not items:
        await message.answer("Твій список бажань поки порожній.")
        return

    text = "❤️ Твій список бажань:\n\n"

    for kind, title, rating in items:
        icon = "🎬" if kind == "movie" else "📚"
        text += f"{icon} {title}\n"

    await message.answer(text)


@router.message(Command("done"))
@router.message(F.text == "⭐ Моя бібліотека")
async def show_done(message: Message):
    items = get_list(message.from_user.id, "done")

    if not items:
        await message.answer(
            "Ти ще не додав фільмів або книг."
        )
        return

    text = "⭐ Переглянуто / Прочитано:\n\n"

    for kind, title, rating in items:
        icon = "🎬" if kind == "movie" else "📚"
        text += f"{icon} {title} — оцінка: {rating}/10\n"

    await message.answer(text)
