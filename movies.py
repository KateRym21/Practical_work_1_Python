
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message

from clients import search_movies, discover_movies
from database import add_want, known_ids
from clients import MOVIE_GENRES

router = Router()


def format_movie(movie):
    return (
        f"🎬 {movie['title']}\n"
        f"📅 Рік: {movie['year'] or 'невідомо'}\n"
        f"⭐ Рейтинг: {movie['rating'] or 'немає'}\n\n"
        f"{movie['overview'][:500]}\n\n"
        f"🔗 {movie['link']}\n"
        f"ID: {movie['id']}"
    )


@router.message(Command("movie"))
async def movie_search(message: Message):
    query = message.text.replace("/movie", "", 1).strip()

    if not query:
        await message.answer(
            "Введи назву фільму:\n/movie Інтерстеллар"
        )
        return

    try:
        movies = await search_movies(query)

        if not movies:
            await message.answer("Фільми не знайдено.")
            return

        for movie in movies:
            await message.answer(format_movie(movie))

    except Exception:
        await message.answer("Помилка пошуку фільмів. Спробуй пізніше.")


@router.message(Command("movies"))
async def movie_recommendations(message: Message):
    genre = message.text.replace("/movies", "", 1).strip().lower()

    if genre not in MOVIE_GENRES:
        await message.answer(
            "Доступні жанри:\n" +
            ", ".join(MOVIE_GENRES.keys()) +
            "\n\nПриклад: /movies комедія"
        )
        return

    try:
        movies = await discover_movies(genre)
        user_id = message.from_user.id
        known = known_ids(user_id, "movie")

        movies = [
            movie for movie in movies
            if movie["id"] not in known
        ]

        if not movies:
            await message.answer("Нових рекомендацій не знайдено.")
            return

        for movie in movies[:5]:
            await message.answer(format_movie(movie))

    except Exception:
        await message.answer("Не вдалося отримати рекомендації.")
