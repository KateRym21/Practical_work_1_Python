def _tmdb_params(**extra) -> dict:
    api_key = os.getenv("TMDB_API_KEY")

    if not api_key:
        raise ValueError("Не задано TMDB_API_KEY")

    return {
        "api_key": api_key,
        "language": "uk-UA",
        **extra
    }