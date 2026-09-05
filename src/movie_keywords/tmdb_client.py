"""TMDB API client for movie indexable keyword data."""

import tmdbsimple

import movie_keywords.config.plot_tags
import movie_keywords.config.plot_themes
import movie_keywords.config.plot_topics
import movie_keywords.imdb_id
import movie_keywords.plot_tags
import movie_keywords.plot_themes
import movie_keywords.plot_topics
import movie_keywords.wikipedia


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

    def load_tmdb_movie_data(self, tmdb_id):
        """Load title, release year, keyword names, and IMDb ID from TMDB."""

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

        imdb_id = None
        try:
            imdb_id = movie_keywords.imdb_id.normalize_imdb_id_from_tmdb_value(
                movie_info["imdb_id"])
        except KeyError:
            pass

        return {
            "title": title,
            "year": int(release_year),
            "human_keywords": keyword_names,
            "imdb_id": imdb_id,
        }

    def load_english_wikipedia_sitelink_by_imdb_id(self, imdb_id):
        """Resolve Wikidata and en.wikipedia sitelink fields from an IMDb tt ID."""

        return self._wikidata_client.load_english_wikipedia_sitelink_by_imdb_id(imdb_id)

    def load_plot_plaintext_for_article_title(self, article_title):
        """Load plot plaintext for an en.wikipedia article title."""

        return self._wikipedia_client.load_plot_plaintext_for_article_title(article_title)

    def load_plot_tag_texts(
            self,
            plot_plaintext,
            tags_source,
            score_threshold):
        """Return ranked plot tag strings scored from the --tags vocabulary."""

        if tags_source == "ngrams":
            tag_score_pairs = movie_keywords.plot_tags.extract_tags_from_plot_plaintext(
                plot_plaintext,
                top_n=movie_keywords.config.plot_tags.DEFAULT_TOP_N)
        elif tags_source == \
                movie_keywords.config.plot_themes.POS_TAGGING_AND_NOUN_PHRASES_SPACY_TAGS_SOURCE:
            tag_score_pairs = \
                movie_keywords.plot_themes.extract_pos_tagging_and_noun_phrases_spacy_tag_score_pairs_from_plot_plaintext(
                    plot_plaintext,
                    top_n=movie_keywords.config.plot_tags.DEFAULT_TOP_N)
        else:
            tag_score_pairs = \
                movie_keywords.plot_themes.extract_vocabulary_tag_score_pairs_from_plot_plaintext(
                    plot_plaintext,
                    tags_source,
                    score_threshold,
                    movie_keywords.config.plot_tags.DEFAULT_TOP_N)

        return movie_keywords.plot_tags.build_distilled_plot_tag_texts_from_tag_score_pairs(
            tag_score_pairs)

    def load_plot_topic_score_pairs(self, plot_plaintext):
        """Return ranked plot topic score pairs used for topics and theme derivation."""

        return movie_keywords.plot_topics.extract_topics_from_plot_plaintext(
            plot_plaintext,
            top_n=movie_keywords.config.plot_themes.INTERNAL_EXTRACTION_CAP)

    def load_plot_theme_texts(
            self,
            plot_plaintext,
            theme_score_threshold,
            topic_score_pairs=None):
        """Return ranked plot theme phrase strings derived from plot topics."""

        theme_score_pairs = movie_keywords.plot_themes.extract_themes_from_plot_plaintext(
            plot_plaintext,
            score_threshold=theme_score_threshold,
            topic_score_pairs=topic_score_pairs)

        return movie_keywords.plot_tags.build_distilled_plot_tag_texts_from_tag_score_pairs(
            theme_score_pairs)

    def load_plot_topic_texts(self, plot_plaintext, topic_score_pairs=None):
        """Return ranked plot topic keyphrase strings extracted from Wikipedia plot plaintext."""

        if topic_score_pairs is None:
            topic_score_pairs = self.load_plot_topic_score_pairs(plot_plaintext)

        topic_score_pairs = topic_score_pairs[
            :movie_keywords.config.plot_topics.DEFAULT_TOP_N]

        return movie_keywords.plot_tags.build_distilled_plot_tag_texts_from_tag_score_pairs(
            topic_score_pairs)

    def load_movie_indexable_record(
            self,
            tmdb_id,
            theme_score_threshold=movie_keywords.config.plot_themes.DEFAULT_THEME_SCORE_THRESHOLD,
            tags_source=movie_keywords.config.plot_themes.DEFAULT_TAGS_SOURCE):
        """Load title, release year, keywords, and Wikipedia plot for one TMDB movie."""

        movie_data = self.load_tmdb_movie_data(tmdb_id)

        wikipedia_result = None
        plot_plaintext = None
        tags = None
        themes = None
        topics = None
        imdb_id = movie_data["imdb_id"]

        if imdb_id is not None:
            sitelink = self.load_english_wikipedia_sitelink_by_imdb_id(imdb_id)
            article_title = None
            try:
                article_title = sitelink["article_title"]
            except KeyError:
                pass

            if article_title is not None:
                plot_plaintext = self.load_plot_plaintext_for_article_title(article_title)

            wikipedia_result = build_wikipedia_result(imdb_id, sitelink, plot_plaintext)

        if plot_plaintext is not None:
            topic_score_pairs = self.load_plot_topic_score_pairs(plot_plaintext)
            tags = self.load_plot_tag_texts(
                plot_plaintext,
                tags_source,
                theme_score_threshold)
            topics = self.load_plot_topic_texts(
                plot_plaintext,
                topic_score_pairs=topic_score_pairs)
            themes = self.load_plot_theme_texts(
                plot_plaintext,
                theme_score_threshold,
                topic_score_pairs=topic_score_pairs)

        record = {
            "title": movie_data["title"],
            "year": movie_data["year"],
            "human_keywords": movie_data["human_keywords"],
            "derived_tags": tags,
            "themes": themes,
            "topics": topics,
            "wikipedia": wikipedia_result,
        }

        return record
