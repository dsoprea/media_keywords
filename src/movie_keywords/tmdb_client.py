"""TMDB API client for movie indexable keyword data."""

import logging

import tmdbsimple

_LOGGER = logging.getLogger(__name__)


def extract_release_year_from_date(release_date):
    """Return the four-digit release year from a TMDB date string."""

    if release_date is None:
        return None

    if release_date == "":
        return None

    return release_date[:4]


def build_keyword_names_from_keywords_payload(keywords_payload):
    """Return keyword name strings from a TMDB movie keywords API payload."""

    keyword_names = []
    for keyword_record in keywords_payload["keywords"]:
        keyword_names.append(keyword_record["name"])

    return keyword_names


class TmdbClient:
    """TMDB v3 client for loading movie title, year, and keywords."""

    def __init__(self, api_key):
        """Store the TMDB API key and configure tmdbsimple."""

        self._api_key = api_key
        tmdbsimple.API_KEY = api_key

    def load_movie_indexable_record(self, tmdb_id):
        """Load title, release year, and keyword names for one TMDB movie."""

        # Fetch movie details and keywords from TMDB.

        movie_client = tmdbsimple.Movies(tmdb_id)
        movie_info = movie_client.info()
        keywords_payload = movie_client.keywords()

        title = movie_info["title"]
        release_date = movie_info["release_date"]
        release_year = extract_release_year_from_date(release_date)
        if release_year is None:
            message = (
                "TMDB movie {tmdb_id} has no release_date"
            ).format(
                tmdb_id=tmdb_id)
            raise ValueError(message)

        keyword_names = build_keyword_names_from_keywords_payload(keywords_payload)

        record = {
            "title": title,
            "year": int(release_year),
            "keywords": keyword_names,
        }

        return record
