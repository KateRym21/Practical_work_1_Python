
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from clients import search_books, discover_books, BOOK_GENRES
from database import known_ids

router = Router()


def format_book(book):
    return (
        f"📚 {book['title']}\n"
        f"✍️ Автор: {book['author'] or 'невідомий'}\n"
        f"📅 Рік: {book['year'] or 'невідомо'}\n"
        f"⭐ Рейтинг: {book['rating'] or 'немає'}\n\n"
        f"{book['overview'][:500]}\n\n"
        f"🔗 {book['link']}\n"
        f"ID: {book['id']}"
    )


@router.message(Command("book"))
async def book_search(message: Message):
    query = message.text.replace("/book", "", 1).strip()

    if not query:
        await message.answer(
            "Введи назву книги:\n/book Гаррі Поттер"
        )
        return

    try:
        books = await search_books(query)

        if not books:
            await message.answer("Книг не знайдено.")
            return

        for book in books:
            await message.answer(format_book(book))

    except Exception:
        await message.answer("Помилка пошуку книг.")


@router.message(Command("books"))
async def book_recommendations(message: Message):
    genre = message.text.replace("/books", "", 1).strip().lower()

    if genre not in BOOK_GENRES:
        await message.answer(
            "Доступні жанри:\n" +
            ", ".join(BOOK_GENRES.keys()) +
            "\n\nПриклад: /books фентезі"
        )
        return

    try:
        books = await discover_books(genre)

        user_id = message.from_user.id
        known = known_ids(user_id, "book")

        books = [
            book for book in books
            if book["id"] not in known
        ]

        if not books:
            await message.answer("Нових книг не знайдено.")
            return

        for book in books[:5]:
            await message.answer(format_book(book))

    except Exception:
        await message.answer("Не вдалося отримати рекомендації.")
