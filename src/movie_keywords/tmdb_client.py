"""TMDB API client for movie indexable keyword data."""

import logging

import tmdbsimple

import movie_keywords.config.plot_tags
import movie_keywords.config.plot_themes
import movie_keywords.imdb_id
import movie_keywords.plot_tags
import movie_keywords.plot_themes
import movie_keywords.wikipedia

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


def build_wikipedia_result(imdb_id, sitelink, plot_plaintext):
    """Build the nested wikipedia object for a movie indexable record."""

    wikidata_item_id = None
    article_title = None
    article_url = None
    if sitelink is not None:
        try:
            wikidata_item_id = sitelink["wikidata_item_id"]
        except KeyError:
            pass
        try:
            article_title = sitelink["article_title"]
        except KeyError:
            pass
        try:
            article_url = sitelink["article_url"]
        except KeyError:
            pass

    return {
        "imdb_id": imdb_id,
        "imdb_url": movie_keywords.imdb_id.build_imdb_title_url(imdb_id),
        "wikidata_item_id": wikidata_item_id,
        "article_title": article_title,
        "article_url": article_url,
        "plot": plot_plaintext,
    }


class TmdbClient:
    """TMDB v3 client for loading movie title, year, keywords, and Wikipedia plot."""

    def __init__(
            self,
            api_key,
            wikidata_client=None,
            wikipedia_client=None):
        """Store the TMDB API key and configure tmdbsimple."""

        self._api_key = api_key
        tmdbsimple.API_KEY = api_key
        self._wikidata_client = wikidata_client
        if wikidata_client is None:
            self._wikidata_client = movie_keywords.wikipedia.WikidataClient()
        self._wikipedia_client = wikipedia_client
        if wikipedia_client is None:
            self._wikipedia_client = movie_keywords.wikipedia.WikipediaClient()

    def load_movie_indexable_record(self, tmdb_id):
        """Load title, release year, keywords, and Wikipedia plot for one TMDB movie."""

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

        # Resolve IMDb ID from TMDB movie info when present.

        imdb_id = None
        try:
            imdb_id = movie_keywords.imdb_id.normalize_imdb_id_from_tmdb_value(
                movie_info["imdb_id"])
        except KeyError:
            pass

        # Resolve Wikipedia plot via Wikidata when an IMDb ID is available.

        wikipedia_result = None
        plot_plaintext = None
        if imdb_id is not None:
            sitelink = self._wikidata_client.load_english_wikipedia_sitelink_by_imdb_id(imdb_id)
            try:
                article_title = sitelink["article_title"]
            except KeyError:
                article_title = None
            if article_title is not None:
                plot_plaintext = self._wikipedia_client.load_plot_plaintext_for_article_title(
                    article_title)
            wikipedia_result = build_wikipedia_result(imdb_id, sitelink, plot_plaintext)

        # Extract plot-derived tags and themes when Wikipedia plot text is available.

        tags = None
        themes = None
        if plot_plaintext is not None:
            tag_score_pairs = movie_keywords.plot_tags.extract_tags_from_plot_plaintext(
                plot_plaintext,
                top_n=movie_keywords.config.plot_tags.DEFAULT_TOP_N)
            tags = []

            for tag_text, _tag_score in tag_score_pairs:
                tags.append(tag_text)

            theme_score_pairs = movie_keywords.plot_themes.extract_themes_from_plot_plaintext(
                plot_plaintext,
                top_n=movie_keywords.config.plot_themes.DEFAULT_TOP_N)
            themes = []

            for theme_text, _theme_score in theme_score_pairs:
                themes.append(theme_text)

        record = {
            "title": title,
            "year": int(release_year),
            "keywords": keyword_names,
            "tags": tags,
            "themes": themes,
            "wikipedia": wikipedia_result,
        }

        return record
