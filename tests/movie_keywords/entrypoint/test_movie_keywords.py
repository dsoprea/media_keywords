import io
import json
from unittest import mock

import movie_keywords.entrypoint.movie_keywords


@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stdout.flush")
@mock.patch("movie_keywords.entrypoint.movie_keywords.sys.stdout", new_callable=io.StringIO)
@mock.patch("movie_keywords.entrypoint.movie_keywords.movie_keywords.tmdb_client.TmdbClient")
def test_main_writes_pretty_json_to_stdout(
        mock_tmdb_client_class,
        mock_stdout,
        mock_stdout_flush):
    """movie_keywords prints title, year, and keywords as indented JSON."""

    mock_tmdb_client = mock.Mock()
    mock_tmdb_client.load_movie_indexable_record.return_value = {
        "title": "Fight Club",
        "year": 1999,
        "keywords": [
            "dual identity",
            "support group",
        ],
        "tags": [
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
    mock_tmdb_client_class.return_value = mock_tmdb_client

    exit_code = movie_keywords.entrypoint.movie_keywords.main(["550"])

    assert exit_code == 0
    mock_tmdb_client.load_movie_indexable_record.assert_called_once_with(550)
    parsed_output = json.loads(mock_stdout.getvalue())
    assert parsed_output == {
        "title": "Fight Club",
        "year": 1999,
        "keywords": [
            "dual identity",
            "support group",
        ],
        "tags": [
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
    mock_stdout_flush.assert_not_called()
