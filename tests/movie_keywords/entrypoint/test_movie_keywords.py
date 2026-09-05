import io
import json
from unittest import mock

import movie_keywords.config.plot_themes
import movie_keywords.entrypoint.movie_keywords


@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stderr", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stdout.flush")
@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stdout", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.tmdb_client.TmdbClient")
def test_main_writes_pretty_json_to_stdout(
        mock_tmdb_client_class,
        mock_stdout,
        mock_stdout_flush,
        mock_stderr):
    """movie_keywords prints title, year, and keywords as indented JSON."""

    mock_tmdb_client = mock.Mock()
    mock_tmdb_client.load_tmdb_movie_data.return_value = {
        "title": "Fight Club",
        "year": 1999,
        "human_keywords": [
            "dual identity",
            "support group",
        ],
        "imdb_id": "tt0137523",
    }
    mock_tmdb_client.load_english_wikipedia_sitelink_by_imdb_id.return_value = {
        "wikidata_item_id": "Q190050",
        "article_title": "Fight Club (film)",
        "article_url": "https://en.wikipedia.org/wiki/Fight_Club_(film)",
    }
    mock_tmdb_client.load_plot_plaintext_for_article_title.return_value = "The narrator is bored."
    mock_tmdb_client.load_plot_tag_texts.return_value = [
        "violence",
        "identity",
    ]
    mock_tmdb_client.load_plot_theme_texts.return_value = [
        "fight club",
    ]
    mock_tmdb_client_class.return_value = mock_tmdb_client

    exit_code = movie_keywords.entrypoint.movie_keywords.main(["550"])

    assert exit_code == 0
    mock_tmdb_client.load_tmdb_movie_data.assert_called_once_with(550)
    mock_tmdb_client.load_english_wikipedia_sitelink_by_imdb_id.assert_called_once_with(
        "tt0137523")
    mock_tmdb_client.load_plot_plaintext_for_article_title.assert_called_once_with(
        "Fight Club (film)")
    mock_tmdb_client.load_plot_tag_texts.assert_called_once_with(
        "The narrator is bored.",
        movie_keywords.config.plot_themes.DEFAULT_TAGS_SOURCE,
        movie_keywords.config.plot_themes.DEFAULT_THEME_SCORE_THRESHOLD)
    mock_tmdb_client.load_plot_theme_texts.assert_called_once_with(
        "The narrator is bored.",
        "keybert",
        movie_keywords.config.plot_themes.DEFAULT_THEME_SCORE_THRESHOLD,
        movie_keywords.config.plot_themes.DEFAULT_TAGS_SOURCE,
        movie_keywords.config.plot_themes.DEFAULT_THEME_TAGS_SOURCE)
    parsed_output = json.loads(mock_stdout.getvalue())
    assert parsed_output == {
        "title": "Fight Club",
        "year": 1999,
        "human_keywords": [
            "dual identity",
            "support group",
        ],
        "derived_tags": [
            "violence",
            "identity",
        ],
        "themes": [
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
    stderr_text = mock_stderr.getvalue()
    assert "loading TMDB movie 550..." in stderr_text
    assert "resolving Wikidata and English Wikipedia for tt0137523..." in stderr_text
    assert "loading Wikipedia plot for Fight Club (film)..." in stderr_text
    assert "extracting plot tags..." in stderr_text
    assert "extracting plot themes (method=keybert)..." in stderr_text
    assert "writing JSON to stdout..." in stderr_text
    mock_stdout_flush.assert_not_called()


@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stderr", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stdout", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.tmdb_client.TmdbClient")
def test_main_passes_tags_source_ngrams_to_theme_extraction(
        mock_tmdb_client_class,
        mock_stdout,
        mock_stderr):
    """movie_keywords passes tags_source ngrams to plot theme extraction."""

    mock_tmdb_client = mock.Mock()
    mock_tmdb_client.load_tmdb_movie_data.return_value = {
        "title": "Fight Club",
        "year": 1999,
        "human_keywords": [],
        "imdb_id": "tt0137523",
    }
    mock_tmdb_client.load_english_wikipedia_sitelink_by_imdb_id.return_value = {
        "wikidata_item_id": "Q190050",
        "article_title": "Fight Club (film)",
        "article_url": "https://en.wikipedia.org/wiki/Fight_Club_(film)",
    }
    mock_tmdb_client.load_plot_plaintext_for_article_title.return_value = "The narrator is bored."
    mock_tmdb_client.load_plot_tag_texts.return_value = []
    mock_tmdb_client.load_plot_theme_texts.return_value = []
    mock_tmdb_client_class.return_value = mock_tmdb_client

    exit_code = movie_keywords.entrypoint.movie_keywords.main(
        ["550", "--tags", "ngrams"])

    assert exit_code == 0
    mock_tmdb_client.load_plot_tag_texts.assert_called_once_with(
        "The narrator is bored.",
        "ngrams",
        movie_keywords.config.plot_themes.DEFAULT_THEME_SCORE_THRESHOLD)
    mock_tmdb_client.load_plot_theme_texts.assert_called_once_with(
        "The narrator is bored.",
        "keybert",
        movie_keywords.config.plot_themes.DEFAULT_THEME_SCORE_THRESHOLD,
        "ngrams",
        movie_keywords.config.plot_themes.DEFAULT_THEME_TAGS_SOURCE)


@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stderr", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stdout", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.tmdb_client.TmdbClient")
def test_main_passes_theme_tags_source_movielens_when_explicit(
        mock_tmdb_client_class,
        mock_stdout,
        mock_stderr):
    """movie_keywords passes explicit --theme-tags movielens for theme extraction."""

    mock_tmdb_client = mock.Mock()
    mock_tmdb_client.load_tmdb_movie_data.return_value = {
        "title": "Fight Club",
        "year": 1999,
        "human_keywords": [],
        "imdb_id": "tt0137523",
    }
    mock_tmdb_client.load_english_wikipedia_sitelink_by_imdb_id.return_value = {
        "wikidata_item_id": "Q190050",
        "article_title": "Fight Club (film)",
        "article_url": "https://en.wikipedia.org/wiki/Fight_Club_(film)",
    }
    mock_tmdb_client.load_plot_plaintext_for_article_title.return_value = "The narrator is bored."
    mock_tmdb_client.load_plot_tag_texts.return_value = []
    mock_tmdb_client.load_plot_theme_texts.return_value = []
    mock_tmdb_client_class.return_value = mock_tmdb_client

    exit_code = movie_keywords.entrypoint.movie_keywords.main([
        "550",
        "--tags",
        movie_keywords.config.plot_themes.DEFAULT_TAGS_SOURCE,
        "--theme-tags",
        "movielens",
    ])

    assert exit_code == 0
    mock_tmdb_client.load_plot_theme_texts.assert_called_once_with(
        "The narrator is bored.",
        "keybert",
        movie_keywords.config.plot_themes.DEFAULT_THEME_SCORE_THRESHOLD,
        movie_keywords.config.plot_themes.DEFAULT_TAGS_SOURCE,
        "movielens")


@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stderr", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stdout", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.tmdb_client.TmdbClient")
def test_main_passes_theme_dependent_when_flag_set(
        mock_tmdb_client_class,
        mock_stdout,
        mock_stderr):
    """movie_keywords passes --theme dependent to plot theme extraction."""

    mock_tmdb_client = mock.Mock()
    mock_tmdb_client.load_tmdb_movie_data.return_value = {
        "title": "Fight Club",
        "year": 1999,
        "human_keywords": [],
        "imdb_id": "tt0137523",
    }
    mock_tmdb_client.load_english_wikipedia_sitelink_by_imdb_id.return_value = {
        "wikidata_item_id": "Q190050",
        "article_title": "Fight Club (film)",
        "article_url": "https://en.wikipedia.org/wiki/Fight_Club_(film)",
    }
    mock_tmdb_client.load_plot_plaintext_for_article_title.return_value = "The narrator is bored."
    mock_tmdb_client.load_plot_tag_texts.return_value = []
    mock_tmdb_client.load_plot_theme_texts.return_value = []
    mock_tmdb_client_class.return_value = mock_tmdb_client

    exit_code = movie_keywords.entrypoint.movie_keywords.main([
        "550",
        "--theme",
        "dependent"])

    assert exit_code == 0
    mock_tmdb_client.load_plot_theme_texts.assert_called_once_with(
        "The narrator is bored.",
        "dependent",
        movie_keywords.config.plot_themes.DEFAULT_THEME_SCORE_THRESHOLD,
        movie_keywords.config.plot_themes.DEFAULT_TAGS_SOURCE,
        movie_keywords.config.plot_themes.DEFAULT_THEME_TAGS_SOURCE)


@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stderr", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stdout", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.tmdb_client.TmdbClient")
def test_main_skips_wikipedia_progress_when_imdb_id_missing(
        mock_tmdb_client_class,
        mock_stdout,
        mock_stderr):
    """movie_keywords omits Wikipedia progress when TMDB has no IMDb ID."""

    mock_tmdb_client = mock.Mock()
    mock_tmdb_client.load_tmdb_movie_data.return_value = {
        "title": "Fight Club",
        "year": 1999,
        "human_keywords": [],
        "imdb_id": None,
    }
    mock_tmdb_client_class.return_value = mock_tmdb_client

    exit_code = movie_keywords.entrypoint.movie_keywords.main(["550"])

    assert exit_code == 0
    mock_tmdb_client.load_english_wikipedia_sitelink_by_imdb_id.assert_not_called()
    parsed_output = json.loads(mock_stdout.getvalue())
    assert parsed_output["wikipedia"] is None
    assert parsed_output["derived_tags"] is None
    assert parsed_output["themes"] is None
    stderr_text = mock_stderr.getvalue()
    assert "loading TMDB movie 550..." in stderr_text
    assert "resolving Wikidata" not in stderr_text
    assert "writing JSON to stdout..." in stderr_text
