import io
import json
from unittest import mock

import movie_keywords.config.plot_themes
import movie_keywords.entrypoint.movie_keywords


@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stderr", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stdout.flush")
@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stdout", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.plot_tags.load_keybert_model")
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.plot_tags.load_spacy_english_model")
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.tmdb_client.TmdbClient")
def test_main_writes_compact_json_line_to_stdout(
        mock_tmdb_client_class,
        mock_load_spacy_english_model,
        mock_load_keybert_model,
        mock_stdout,
        mock_stdout_flush,
        mock_stderr):
    """movie_keywords prints title, year, and keywords as one compact JSON line."""

    mock_tmdb_client = mock.Mock()
    mock_tmdb_client.load_movie_indexable_record.return_value = {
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
        "topics": [
            "identity crisis",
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
    mock_tmdb_client_class.return_value = mock_tmdb_client

    exit_code = movie_keywords.entrypoint.movie_keywords.main(
        ["--tmdb-backend", "--id", "550"])

    assert exit_code == 0
    mock_load_spacy_english_model.assert_called_once_with()
    mock_load_keybert_model.assert_called_once_with()
    mock_tmdb_client.load_movie_indexable_record.assert_called_once_with(
        550,
        theme_score_threshold=movie_keywords.config.plot_themes.DEFAULT_THEME_SCORE_THRESHOLD,
        tags_source=movie_keywords.config.plot_themes.DEFAULT_TAGS_SOURCE)
    stdout_text = mock_stdout.getvalue()
    assert stdout_text.endswith("\n")
    assert "\n" not in stdout_text.rstrip("\n")
    parsed_output = json.loads(stdout_text.strip())
    assert parsed_output == mock_tmdb_client.load_movie_indexable_record.return_value
    stderr_text = mock_stderr.getvalue()
    assert "loading spaCy and KeyBERT models..." in stderr_text
    assert "loading TMDB movie 550..." in stderr_text
    mock_stdout_flush.assert_not_called()


@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stderr", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stdout", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.plot_tags.load_keybert_model")
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.plot_tags.load_spacy_english_model")
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.tmdb_client.TmdbClient")
def test_main_defaults_to_tmdb_backend_without_tmdb_backend_flag(
        mock_tmdb_client_class,
        mock_load_spacy_english_model,
        mock_load_keybert_model,
        mock_stdout,
        mock_stderr):
    """movie_keywords uses the TMDB backend when --tmdb-backend is omitted."""

    mock_tmdb_client = mock.Mock()
    mock_tmdb_client.load_movie_indexable_record.return_value = {
        "title": "Fight Club",
        "year": 1999,
        "human_keywords": [],
        "derived_tags": None,
        "themes": None,
        "topics": None,
        "wikipedia": None,
    }
    mock_tmdb_client_class.return_value = mock_tmdb_client

    exit_code = movie_keywords.entrypoint.movie_keywords.main(["--id", "550"])

    assert exit_code == 0
    mock_tmdb_client.load_movie_indexable_record.assert_called_once_with(
        550,
        theme_score_threshold=movie_keywords.config.plot_themes.DEFAULT_THEME_SCORE_THRESHOLD,
        tags_source=movie_keywords.config.plot_themes.DEFAULT_TAGS_SOURCE)


@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stderr", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stdout", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.plot_tags.load_keybert_model")
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.plot_tags.load_spacy_english_model")
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.tmdb_client.TmdbClient")
def test_main_passes_tags_source_ngrams_to_tag_extraction(
        mock_tmdb_client_class,
        mock_load_spacy_english_model,
        mock_load_keybert_model,
        mock_stdout,
        mock_stderr):
    """movie_keywords passes tags_source ngrams to load_movie_indexable_record."""

    mock_tmdb_client = mock.Mock()
    mock_tmdb_client.load_movie_indexable_record.return_value = {
        "title": "Fight Club",
        "year": 1999,
        "human_keywords": [],
        "derived_tags": [],
        "themes": [],
        "topics": [],
        "wikipedia": None,
    }
    mock_tmdb_client_class.return_value = mock_tmdb_client

    exit_code = movie_keywords.entrypoint.movie_keywords.main(
        ["--tmdb-backend", "--id", "550", "--tags", "ngrams"])

    assert exit_code == 0
    mock_tmdb_client.load_movie_indexable_record.assert_called_once_with(
        550,
        theme_score_threshold=movie_keywords.config.plot_themes.DEFAULT_THEME_SCORE_THRESHOLD,
        tags_source="ngrams")


@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stderr", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stdout", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.plot_tags.load_keybert_model")
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.plot_tags.load_spacy_english_model")
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.tmdb_client.TmdbClient")
def test_main_skips_wikipedia_when_imdb_id_missing(
        mock_tmdb_client_class,
        mock_load_spacy_english_model,
        mock_load_keybert_model,
        mock_stdout,
        mock_stderr):
    """movie_keywords emits null wikipedia when TMDB has no IMDb ID."""

    mock_tmdb_client = mock.Mock()
    mock_tmdb_client.load_movie_indexable_record.return_value = {
        "title": "Fight Club",
        "year": 1999,
        "human_keywords": [],
        "derived_tags": None,
        "themes": None,
        "topics": None,
        "wikipedia": None,
    }
    mock_tmdb_client_class.return_value = mock_tmdb_client

    exit_code = movie_keywords.entrypoint.movie_keywords.main(
        ["--tmdb-backend", "--id", "550"])

    assert exit_code == 0
    parsed_output = json.loads(mock_stdout.getvalue().strip())
    assert parsed_output["wikipedia"] is None
    assert parsed_output["derived_tags"] is None
    stderr_text = mock_stderr.getvalue()
    assert "loading TMDB movie 550..." in stderr_text


def test_main_errors_when_no_tmdb_id_and_stdin_is_terminal():
    """movie_keywords errors when --id is omitted and stdin is a terminal."""

    with mock.patch(
            "movie_keywords.entrypoint.movie_keywords.sys.stdin.isatty",
            return_value=True):
        try:
            movie_keywords.entrypoint.movie_keywords.main([])
        except SystemExit as exit_error:
            assert exit_error.code != 0
        else:
            raise AssertionError("expected SystemExit")

        try:
            movie_keywords.entrypoint.movie_keywords.main(
                ["--theme-score-threshold", "0.35"])
        except SystemExit as exit_error:
            assert exit_error.code != 0
        else:
            raise AssertionError("expected SystemExit")


def test_main_errors_when_stdin_redirected_but_empty():
    """movie_keywords errors when redirected stdin contains no TMDB movie IDs."""

    with mock.patch(
            "movie_keywords.entrypoint.movie_keywords.sys.stdin.isatty",
            return_value=False):
        with mock.patch(
                "movie_keywords.entrypoint.movie_keywords.sys.stdin.read",
                return_value="   \n"):
            try:
                movie_keywords.entrypoint.movie_keywords.main([])
            except SystemExit as exit_error:
                assert exit_error.code != 0
            else:
                raise AssertionError("expected SystemExit")


@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stderr", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stdout", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.plot_tags.load_keybert_model")
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.plot_tags.load_spacy_english_model")
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.tmdb_client.TmdbClient")
def test_main_writes_one_json_line_per_tmdb_id(
        mock_tmdb_client_class,
        mock_load_spacy_english_model,
        mock_load_keybert_model,
        mock_stdout,
        mock_stderr):
    """movie_keywords prints one compact JSON line per --id."""

    mock_tmdb_client = mock.Mock()
    mock_tmdb_client.load_movie_indexable_record.side_effect = [
        {
            "title": "Fight Club",
            "year": 1999,
            "human_keywords": [],
            "derived_tags": None,
            "themes": None,
            "topics": None,
            "wikipedia": None,
        },
        {
            "title": "Inception",
            "year": 2010,
            "human_keywords": [],
            "derived_tags": None,
            "themes": None,
            "topics": None,
            "wikipedia": None,
        },
    ]
    mock_tmdb_client_class.return_value = mock_tmdb_client

    exit_code = movie_keywords.entrypoint.movie_keywords.main(
        ["--tmdb-backend", "--id", "550", "--id", "27205"])

    assert exit_code == 0
    assert mock_tmdb_client.load_movie_indexable_record.call_count == 2
    stdout_lines = mock_stdout.getvalue().splitlines()
    assert len(stdout_lines) == 2
    first_record = json.loads(stdout_lines[0])
    second_record = json.loads(stdout_lines[1])
    assert first_record["title"] == "Fight Club"
    assert second_record["title"] == "Inception"


@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stderr", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stdout", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.plot_tags.load_keybert_model")
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.plot_tags.load_spacy_english_model")
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.tmdb_client.TmdbClient")
@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stdin.isatty", return_value=False)
@mock.patch(
    "movie_keywords.entrypoint.movie_keywords.sys.stdin.read",
    return_value="550 27205\n")
def test_main_reads_whitespace_delimited_tmdb_ids_from_stdin(
        mock_stdin_read,
        mock_stdin_isatty,
        mock_tmdb_client_class,
        mock_load_spacy_english_model,
        mock_load_keybert_model,
        mock_stdout,
        mock_stderr):
    """movie_keywords reads movie IDs from redirected stdin when --id is omitted."""

    mock_tmdb_client = mock.Mock()
    mock_tmdb_client.load_movie_indexable_record.side_effect = [
        {
            "title": "Fight Club",
            "year": 1999,
            "human_keywords": [],
            "derived_tags": None,
            "themes": None,
            "topics": None,
            "wikipedia": None,
        },
        {
            "title": "Inception",
            "year": 2010,
            "human_keywords": [],
            "derived_tags": None,
            "themes": None,
            "topics": None,
            "wikipedia": None,
        },
    ]
    mock_tmdb_client_class.return_value = mock_tmdb_client

    exit_code = movie_keywords.entrypoint.movie_keywords.main([])

    assert exit_code == 0
    mock_stdin_isatty.assert_called_once_with()
    mock_stdin_read.assert_called_once_with()
    assert mock_tmdb_client.load_movie_indexable_record.call_count == 2
    mock_tmdb_client.load_movie_indexable_record.assert_any_call(
        550,
        theme_score_threshold=movie_keywords.config.plot_themes.DEFAULT_THEME_SCORE_THRESHOLD,
        tags_source=movie_keywords.config.plot_themes.DEFAULT_TAGS_SOURCE)
    mock_tmdb_client.load_movie_indexable_record.assert_any_call(
        27205,
        theme_score_threshold=movie_keywords.config.plot_themes.DEFAULT_THEME_SCORE_THRESHOLD,
        tags_source=movie_keywords.config.plot_themes.DEFAULT_TAGS_SOURCE)
    assert len(mock_stdout.getvalue().splitlines()) == 2


@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stderr", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stdout", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.plot_tags.load_keybert_model")
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.plot_tags.load_spacy_english_model")
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.tmdb_client.TmdbClient")
def test_main_warms_up_nlp_models_once(
        mock_tmdb_client_class,
        mock_load_spacy_english_model,
        mock_load_keybert_model,
        mock_stdout,
        mock_stderr):
    """movie_keywords loads spaCy and KeyBERT once before processing multiple IDs."""

    mock_tmdb_client = mock.Mock()
    mock_tmdb_client.load_movie_indexable_record.return_value = {
        "title": "Fight Club",
        "year": 1999,
        "human_keywords": [],
        "derived_tags": None,
        "themes": None,
        "topics": None,
        "wikipedia": None,
    }
    mock_tmdb_client_class.return_value = mock_tmdb_client

    movie_keywords.entrypoint.movie_keywords.main(
        ["--tmdb-backend", "--id", "550", "--id", "27205"])

    assert mock_load_spacy_english_model.call_count == 1
    assert mock_load_keybert_model.call_count == 1
    assert mock_tmdb_client.load_movie_indexable_record.call_count == 2
