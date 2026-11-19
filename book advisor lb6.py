"""Клієнти до TMDB (фільми) та Google Books (книги)."""
import os
import random
import re

import httpx

TMDB_URL = "https://api.themoviedb.org/3"
POSTER_URL = "https://image.tmdb.org/t/p/w500"
BOOKS_URL = "https://www.googleapis.com/books/v1/volumes"
TIMEOUT = 15

# назва жанру для користувача -> id жанру в TMDB
MOVIE_GENRES = {
    "бойовик": 28,
    "комедія": 35,
    "драма": 18,
    "жахи": 27,
    "фантастика": 878,
    "трилер": 53,
    "мультфільм": 16,
    "романтика": 10749,
    "детектив": 9648,
    "фентезі": 14,
}

# назва жанру для користувача -> тема (subject) у Google Books
BOOK_GENRES = {
    "фентезі": "fantasy",
    "фантастика": "science fiction",
    "детектив": "detective",
    "романтика": "romance",
    "трилер": "thriller",
    "жахи": "horror",
    "історія": "history",
    "психологія": "psychology",
    "саморозвиток": "self-help",
    "гумор": "humor",
}


async def _get(url: str, params: dict) -> dict:
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        response = await client.get(url, params=params)
        response.raise_for_status()
        return response.json()


# ---------- фільми ----------

def _movie(m: dict) -> dict:
    date = m.get("release_date") or ""
    rating = m.get("vote_average")
    poster = m.get("poster_path")
    return {
        "kind": "movie",
        "id": str(m["id"]),
        "title": m.get("title") or "Без назви",
        "author": "",
        "year": date[:4],
        "rating": round(rating, 1) if rating else None,
        "overview": m.get("overview") or "",
        "poster": f"{POSTER_URL}{poster}" if poster else None,
        "link": f"https://www.themoviedb.org/movie/{m['id']}",
    }


def _tmdb_params(**extra) -> dict:
    return {"api_key": os.getenv("TMDB_API_KEY"), "language": "uk-UA", **extra}


async def search_movies(query: str, limit: int = 3) -> list[dict]:
    data = await _get(f"{TMDB_URL}/search/movie", _tmdb_params(query=query))
    return [_movie(m) for m in data.get("results", [])[:limit]]


async def discover_movies(genre: str) -> list[dict]:
    """Популярні й добре оцінені фільми жанру (випадкова сторінка)."""
    params = _tmdb_params(
        with_genres=MOVIE_GENRES[genre],
        sort_by="vote_average.desc",
        **{"vote_count.gte": 1000},
        page=random.randint(1, 5),
    )
    data = await _get(f"{TMDB_URL}/discover/movie", params)
    return [_movie(m) for m in data.get("results", [])]


# ---------- книги ----------

def _book(b: dict) -> dict:
    v = b.get("volumeInfo", {})
    image = (v.get("imageLinks") or {}).get("thumbnail")
    if image:
        image = image.replace("http://", "https://")
    description = re.sub(r"<[^>]+>", "", v.get("description") or "")
    return {
        "kind": "book",
        "id": b["id"],
        "title": v.get("title") or "Без назви",
        "author": ", ".join((v.get("authors") or [])[:2]),
        "year": (v.get("publishedDate") or "")[:4],
        "rating": v.get("averageRating"),
        "overview": description,
        "poster": image,
        "link": v.get("infoLink") or "",
    }


def _books_params(**extra) -> dict:
    params = {"printType": "books", **extra}
    key = os.getenv("GOOGLE_BOOKS_API_KEY")
    if key:
        params["key"] = key
    return params


async def search_books(query: str, limit: int = 3) -> list[dict]:
    data = await _get(BOOKS_URL, _books_params(q=query, maxResults=limit))
    return [_book(b) for b in data.get("items", [])]


async def discover_books(genre: str) -> list[dict]:
    params = _books_params(
        q=f"subject:{BOOK_GENRES[genre]}",
        orderBy="relevance",
        maxResults=20,
        startIndex=random.randint(0, 60),
    )
    data = await _get(BOOKS_URL, params)
    return [_book(b) for b in data.get("items", [])]