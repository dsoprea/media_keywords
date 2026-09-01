"""Normalize TMDB IMDb identifiers and build canonical IMDb title URLs."""

import movie_keywords.config.wikimedia


def normalize_imdb_id_from_tmdb_value(tmdb_imdb_value):
    """Return a canonical tt-prefixed IMDb ID from a TMDB movie imdb_id field."""

    if tmdb_imdb_value is None:
        return None

    if tmdb_imdb_value == "":
        return None

    if tmdb_imdb_value == 0:
        return None

    raw_text = str(tmdb_imdb_value).strip()
    if raw_text == "":
        return None

    if raw_text.startswith("tt"):
        numeric_part = raw_text[2:]
    else:
        numeric_part = raw_text

    if not numeric_part.isdigit():
        return None

    if len(numeric_part) < 7:
        numeric_part = numeric_part.zfill(7)

    return "tt{numeric_part}".format(numeric_part=numeric_part)


def build_imdb_title_url(imdb_id):
    """Return the IMDb title URL for a canonical tt-prefixed IMDb ID."""

    return "{prefix}{imdb_id}/".format(
        prefix=movie_keywords.config.wikimedia.IMDB_TITLE_URL_PREFIX,
        imdb_id=imdb_id)
