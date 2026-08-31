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
    """load_movie_indexable_record combines movie info and keyword names."""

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
                "keywords": [
                    {"id": 825, "name": "support group"},
                    {"id": 851, "name": "dual identity"},
                ],
            }

    monkeypatch.setattr(movie_keywords.tmdb_client.tmdbsimple, "Movies", FakeMovies)
    client = movie_keywords.tmdb_client.TmdbClient(api_key="test-key")
    record = client.load_movie_indexable_record(550)
    assert record == {
        "title": "Fight Club",
        "year": 1999,
        "keywords": [
            "support group",
            "dual identity",
        ],
    }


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
