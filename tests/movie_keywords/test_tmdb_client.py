import movie_keywords.config.plot_themes
import movie_keywords.tmdb_client


def test_extract_release_year_from_date():
    """extract_release_year_from_date returns the leading four-digit year."""

    release_year = movie_keywords.tmdb_client.extract_release_year_from_date("1999-10-15")
    assert release_year == "1999"


def test_extract_release_year_from_date_missing():
    """extract_release_year_from_date returns None for empty input."""

    release_year = movie_keywords.tmdb_client.extract_release_year_from_date("")
    assert release_year is None


def test_build_keyword_names_from_keywords_payload():
    """build_keyword_names_from_keywords_payload returns keyword name strings."""

    keyword_names = movie_keywords.tmdb_client.build_keyword_names_from_keywords_payload({
        "id": 550,
        "keywords": [
            {"id": 825, "name": "support group"},
            {"id": 851, "name": "dual identity"},
        ],
    })
    assert keyword_names == [
        "support group",
        "dual identity",
    ]


def test_load_movie_indexable_record(monkeypatch):
    """load_movie_indexable_record combines movie info, keywords, and Wikipedia plot."""

    class FakeMovies:
        def __init__(self, tmdb_id):
            self.tmdb_id = tmdb_id

        def info(self):
            return {
                "title": "Fight Club",
                "release_date": "1999-10-15",
                "imdb_id": "0137523",
            }

        def keywords(self):
            return {
                "id": self.tmdb_id,
                "keywords": [
                    {"id": 825, "name": "support group"},
                    {"id": 851, "name": "dual identity"},
                ],
            }

    class FakeWikidataClient:
        def load_english_wikipedia_sitelink_by_imdb_id(self, imdb_id):
            return {
                "wikidata_item_id": "Q190050",
                "article_title": "Fight Club (film)",
                "article_url": "https://en.wikipedia.org/wiki/Fight_Club_(film)",
            }

    class FakeWikipediaClient:
        def load_plot_plaintext_for_article_title(self, article_title):
            return "The narrator is bored."

    monkeypatch.setattr(movie_keywords.tmdb_client.tmdbsimple, "Movies", FakeMovies)
    monkeypatch.setattr(
        movie_keywords.tmdb_client.movie_keywords.plot_themes,
        "extract_pos_tagging_and_noun_phrases_spacy_tag_score_pairs_from_plot_plaintext",
        lambda plot_plaintext, top_n: [
            ("violence", 0.8),
            ("identity", 0.7),
        ])
    monkeypatch.setattr(
        movie_keywords.tmdb_client.movie_keywords.plot_topics,
        "extract_topics_from_plot_plaintext",
        lambda plot_plaintext, top_n: [
            ("identity crisis", 0.6),
            ("fight club", 0.9),
        ])
    monkeypatch.setattr(
        movie_keywords.tmdb_client.movie_keywords.plot_themes,
        "extract_themes_from_plot_plaintext",
        lambda plot_plaintext, score_threshold, topic_score_pairs=None: [
            ("fight club", 0.9),
        ])
    client = movie_keywords.tmdb_client.TmdbClient(
        api_key="test-key",
        wikidata_client=FakeWikidataClient(),
        wikipedia_client=FakeWikipediaClient())
    record = client.load_movie_indexable_record(550)
    assert record == {
        "title": "Fight Club",
        "year": 1999,
        "human_keywords": [
            "support group",
            "dual identity",
        ],
        "derived_tags": [
            "violence",
            "identity",
        ],
        "themes": [
            "fight club",
        ],
        "topics": [
            "identity crisis",
            "fight club",
        ],
        "wikipedia": {
            "imdb_id": "tt0137523",
            "imdb_url": "https://www.imdb.com/title/tt0137523/",
            "wikidata_item_id": "Q190050",
            "article_title": "Fight Club (film)",
            "article_url": "https://en.wikipedia.org/wiki/Fight_Club_(film)",
            "plot": "The narrator is bored.",
        },
    }


def test_load_movie_indexable_record_no_imdb_id(monkeypatch):
    """load_movie_indexable_record sets wikipedia null when TMDB omits imdb_id."""

    class FakeMovies:
        def __init__(self, tmdb_id):
            self.tmdb_id = tmdb_id

        def info(self):
            return {
                "title": "Fight Club",
                "release_date": "1999-10-15",
            }

        def keywords(self):
            return {
                "id": self.tmdb_id,
                "keywords": [],
            }

    monkeypatch.setattr(movie_keywords.tmdb_client.tmdbsimple, "Movies", FakeMovies)
    client = movie_keywords.tmdb_client.TmdbClient(api_key="test-key")
    record = client.load_movie_indexable_record(550)
    assert record["wikipedia"] is None
    assert record["derived_tags"] is None
    assert record["themes"] is None
    assert record["topics"] is None


def test_load_movie_indexable_record_missing_release_date(monkeypatch):
    """load_movie_indexable_record raises when release_date is absent."""

    class FakeMovies:
        def __init__(self, tmdb_id):
            self.tmdb_id = tmdb_id

        def info(self):
            return {
                "title": "Untitled",
                "release_date": "",
            }

        def keywords(self):
            return {
                "id": self.tmdb_id,
                "keywords": [],
            }

    monkeypatch.setattr(movie_keywords.tmdb_client.tmdbsimple, "Movies", FakeMovies)
    client = movie_keywords.tmdb_client.TmdbClient(api_key="test-key")
    try:
        client.load_movie_indexable_record(1)
    except ValueError as error:
        assert "no release_date" in str(error)

        return

    raise AssertionError("expected ValueError for missing release_date")
