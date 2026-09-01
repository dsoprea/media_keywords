import movie_keywords.imdb_id


def test_normalize_imdb_id_from_tmdb_value_pads_numeric():
    """normalize_imdb_id_from_tmdb_value zero-pads short numeric TMDB values."""

    imdb_id = movie_keywords.imdb_id.normalize_imdb_id_from_tmdb_value("137523")
    assert imdb_id == "tt0137523"


def test_normalize_imdb_id_from_tmdb_value_preserves_tt_prefix():
    """normalize_imdb_id_from_tmdb_value keeps an existing tt prefix."""

    imdb_id = movie_keywords.imdb_id.normalize_imdb_id_from_tmdb_value("tt0137523")
    assert imdb_id == "tt0137523"


def test_normalize_imdb_id_from_tmdb_value_empty_returns_none():
    """normalize_imdb_id_from_tmdb_value returns None for empty inputs."""

    assert movie_keywords.imdb_id.normalize_imdb_id_from_tmdb_value(None) is None
    assert movie_keywords.imdb_id.normalize_imdb_id_from_tmdb_value("") is None
    assert movie_keywords.imdb_id.normalize_imdb_id_from_tmdb_value(0) is None


def test_build_imdb_title_url():
    """build_imdb_title_url returns the canonical IMDb title URL with trailing slash."""

    imdb_url = movie_keywords.imdb_id.build_imdb_title_url("tt0137523")
    assert imdb_url == "https://www.imdb.com/title/tt0137523/"
