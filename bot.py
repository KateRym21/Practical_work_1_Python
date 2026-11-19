"""Телеграм-бот: книжковий і фільмовий порадник."""
import asyncio
import html
import logging
import os
import random
from textwrap import shorten

import httpx
from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import BotCommand, CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv

import api
import db

load_dotenv()
router = Router()

# Кеш показаних карток, щоб кнопки знали назву твору.
# Після перезапуску бота очищується (для першої версії цього досить).
CARDS: dict[tuple[str, str], dict] = {}

KIND_NAMES = {"movie": "🎬 Фільм", "book": "📚 Книга"}
GENRES = {"movie": list(api.MOVIE_GENRES), "book": list(api.BOOK_GENRES)}

HELP_TEXT = (
    "Я підкажу, що подивитися або почитати.\n\n"
    "/recommend — порада за жанром\n"
    "/random — випадкова порада\n"
    "/movie <i>назва</i> — знайти фільм\n"
    "/book <i>назва</i> — знайти книгу\n"
    "/watchlist — мій список «хочу»\n"
    "/seen — що вже переглянуто/прочитано"
)


# ---------- картки ----------

def card_text(item: dict) -> str:
    icon = "🎬" if item["kind"] == "movie" else "📚"
    parts = [f"{icon} <b>{html.escape(item['title'])}</b>"]

    rating = f"⭐ {item['rating']}" if item["rating"] else ""
    meta = [str(x) for x in (item["author"], item["year"], rating) if x]
    if meta:
        parts.append(html.escape(" · ".join(meta)))

    overview = item["overview"].strip()
    if overview:
        parts.append(html.escape(shorten(overview, 500, placeholder="…")))

    if item["link"]:
        parts.append(f'<a href="{html.escape(item["link"])}">Детальніше</a>')
    return "\n\n".join(parts)


async def send_card(message: Message, item: dict, genre: str | None = None) -> None:
    kind, ext_id = item["kind"], item["id"]
    CARDS[(kind, ext_id)] = item

    done_text = "✅ Вже бачив" if kind == "movie" else "✅ Вже читав"
    kb = InlineKeyboardBuilder()
    kb.button(text="➕ Хочу", callback_data=f"add:{kind}:{ext_id}")
    kb.button(text=done_text, callback_data=f"done:{kind}:{ext_id}")
    if genre:
        kb.button(text="🔄 Ще варіант", callback_data=f"more:{kind}:{genre}")
    kb.adjust(2, 1)

    text, markup = card_text(item), kb.as_markup()
    if item["poster"]:
        try:
            await message.answer_photo(item["poster"], caption=text, reply_markup=markup)
            return
        except TelegramBadRequest:
            pass  # битий постер — показуємо без нього
    await message.answer(text, reply_markup=markup)


# ---------- пошук і рекомендації ----------

async def search(message: Message, command: CommandObject, kind: str) -> None:
    if not command.args:
        example = "/movie Інтерстеллар" if kind == "movie" else "/book Дюна"
        await message.answer(f"Напиши назву після команди, наприклад: {example}")
        return
    try:
        func = api.search_movies if kind == "movie" else api.search_books
        items = await func(command.args)
    except httpx.HTTPError:
        await message.answer("Не вдалося звʼязатися з сервісом. Спробуй пізніше.")
        return
    if not items:
        await message.answer("Нічого не знайшов. Спробуй іншу назву.")
        return
    for item in items:
        await send_card(message, item)


async def recommend(message: Message, user_id: int, kind: str, genre: str) -> None:
    try:
        func = api.discover_movies if kind == "movie" else api.discover_books
        items = await func(genre)
    except httpx.HTTPError:
        await message.answer("Не вдалося звʼязатися з сервісом. Спробуй пізніше.")
        return

    known = db.known_ids(user_id, kind)
    items = [i for i in items if i["id"] not in known]
    if not items:
        await message.answer("Нового не знайшов. Спробуй інший жанр.")
        return
    await send_card(message, random.choice(items), genre)


# ---------- команди ----------

@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(f"Привіт! 👋\n\n{HELP_TEXT}")


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(HELP_TEXT)


@router.message(Command("movie"))
async def cmd_movie(message: Message, command: CommandObject) -> None:
    await search(message, command, "movie")


@router.message(Command("book"))
async def cmd_book(message: Message, command: CommandObject) -> None:
    await search(message, command, "book")


@router.message(Command("recommend"))
async def cmd_recommend(message: Message) -> None:
    kb = InlineKeyboardBuilder()
    for kind, name in KIND_NAMES.items():
        kb.button(text=name, callback_data=f"rk:{kind}")
    await message.answer("Що радити?", reply_markup=kb.as_markup())


@router.message(Command("random"))
async def cmd_random(message: Message) -> None:
    kind = random.choice(list(KIND_NAMES))
    genre = random.choice(GENRES[kind])
    await recommend(message, message.from_user.id, kind, genre)


@router.message(Command("watchlist"))
async def cmd_watchlist(message: Message) -> None:
    rows = db.get_list(message.from_user.id, "want")
    if not rows:
        await message.answer("Список порожній. Натискай «➕ Хочу» під картками.")
        return
    lines = [f"{'🎬' if k == 'movie' else '📚'} {html.escape(t)}" for k, t, _ in rows]
    await message.answer("<b>Хочу переглянути/прочитати:</b>\n" + "\n".join(lines))


@router.message(Command("seen"))
async def cmd_seen(message: Message) -> None:
    rows = db.get_list(message.from_user.id, "done")
    if not rows:
        await message.answer("Поки нічого не оцінено.")
        return
    lines = [
        f"{'🎬' if k == 'movie' else '📚'} {html.escape(t)} — {r}/10" for k, t, r in rows
    ]
    await message.answer("<b>Вже переглянуто/прочитано:</b>\n" + "\n".join(lines))


# ---------- кнопки ----------

@router.callback_query(F.data.startswith("rk:"))
async def on_pick_kind(cb: CallbackQuery) -> None:
    kind = cb.data.split(":")[1]
    kb = InlineKeyboardBuilder()
    for genre in GENRES[kind]:
        kb.button(text=genre.capitalize(), callback_data=f"rg:{kind}:{genre}")
    kb.adjust(2)
    await cb.message.edit_text("Обери жанр:", reply_markup=kb.as_markup())
    await cb.answer()


@router.callback_query(F.data.startswith(("rg:", "more:")))
async def on_genre(cb: CallbackQuery) -> None:
    _, kind, genre = cb.data.split(":", 2)
    await cb.answer()
    await recommend(cb.message, cb.from_user.id, kind, genre)


@router.callback_query(F.data.startswith("add:"))
async def on_add(cb: CallbackQuery) -> None:
    _, kind, ext_id = cb.data.split(":", 2)
    item = CARDS.get((kind, ext_id))
    db.add_want(cb.from_user.id, kind, ext_id, item["title"] if item else ext_id)
    await cb.answer("Додано до списку ✅")


@router.callback_query(F.data.startswith("done:"))
async def on_done(cb: CallbackQuery) -> None:
    _, kind, ext_id = cb.data.split(":", 2)
    kb = InlineKeyboardBuilder()
    for n in range(1, 11):
        kb.button(text=str(n), callback_data=f"rate:{kind}:{ext_id}:{n}")
    kb.adjust(5)
    await cb.message.edit_reply_markup(reply_markup=kb.as_markup())
    await cb.answer("Постав оцінку від 1 до 10")


@router.callback_query(F.data.startswith("rate:"))
async def on_rate(cb: CallbackQuery) -> None:
    _, kind, ext_id, rating = cb.data.split(":", 3)
    item = CARDS.get((kind, ext_id))
    title = item["title"] if item else ext_id
    db.mark_done(cb.from_user.id, kind, ext_id, title, int(rating))
    await cb.message.edit_reply_markup(reply_markup=None)
    await cb.answer(f"Збережено: {rating}/10")


# ---------- запуск ----------

async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    token = os.getenv("BOT_TOKEN")
    if not token or not os.getenv("TMDB_API_KEY"):
        raise SystemExit("Заповни BOT_TOKEN і TMDB_API_KEY у файлі .env")

    db.init()
    bot = Bot(token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_router(router)

    await bot.set_my_commands(
        [
            BotCommand(command="recommend", description="Порада за жанром"),
            BotCommand(command="random", description="Випадкова порада"),
            BotCommand(command="movie", description="Знайти фільм"),
            BotCommand(command="book", description="Знайти книгу"),
            BotCommand(command="watchlist", description="Мій список «хочу»"),
            BotCommand(command="seen", description="Переглянуте й прочитане"),
        ]
    )
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())