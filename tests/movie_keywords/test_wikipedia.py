from unittest import mock

import movie_keywords.wikipedia


def _build_mock_response(status_code, json_body):
    mock_response = mock.Mock()
    mock_response.status_code = status_code
    mock_response.json.return_value = json_body
    return mock_response


def test_resolve_wikidata_item_id_by_imdb_id_unique_item():
    """resolve_wikidata_item_id_by_imdb_id returns Item.id from wbgraphql."""

    mock_session = mock.Mock()
    mock_session.post.return_value = _build_mock_response(
        200,
        {
            "data": {
                "itemByExternalId": {
                    "id": "Q190050",
                },
            },
        })

    client = movie_keywords.wikipedia.WikidataClient(session=mock_session)
    item_id = client.resolve_wikidata_item_id_by_imdb_id("tt0137523")
    assert item_id == "Q190050"


def test_resolve_wikidata_item_id_by_imdb_id_non_unique():
    """resolve_wikidata_item_id_by_imdb_id uses the first item on ExternalIdNonUnique."""

    mock_session = mock.Mock()
    mock_session.post.return_value = _build_mock_response(
        200,
        {
            "data": {
                "itemByExternalId": {
                    "items": [
                        "Q1",
                        "Q2",
                    ],
                },
            },
        })

    client = movie_keywords.wikipedia.WikidataClient(session=mock_session)
    item_id = client.resolve_wikidata_item_id_by_imdb_id("tt0137523")
    assert item_id == "Q1"


def test_resolve_wikidata_item_id_by_imdb_id_no_match():
    """resolve_wikidata_item_id_by_imdb_id returns None when wbgraphql has no item."""

    mock_session = mock.Mock()
    mock_session.post.return_value = _build_mock_response(
        200,
        {
            "data": {
                "itemByExternalId": {},
            },
        })

    client = movie_keywords.wikipedia.WikidataClient(session=mock_session)
    item_id = client.resolve_wikidata_item_id_by_imdb_id("tt0137523")
    assert item_id is None


def test_load_english_wikipedia_sitelink():
    """load_english_wikipedia_sitelink reads enwiki title and URL from wbgetentities."""

    mock_session = mock.Mock()
    mock_session.get.return_value = _build_mock_response(
        200,
        {
            "entities": {
                "Q190050": {
                    "sitelinks": {
                        "enwiki": {
                            "title": "Fight Club (film)",
                            "url": "https://en.wikipedia.org/wiki/Fight_Club_(film)",
                        },
                    },
                },
            },
        })

    client = movie_keywords.wikipedia.WikidataClient(session=mock_session)
    article_title, article_url = client.load_english_wikipedia_sitelink("Q190050")
    assert article_title == "Fight Club (film)"
    assert article_url == "https://en.wikipedia.org/wiki/Fight_Club_(film)"


def test_load_english_wikipedia_sitelink_missing_enwiki():
    """load_english_wikipedia_sitelink returns None fields when enwiki is absent."""

    mock_session = mock.Mock()
    mock_session.get.return_value = _build_mock_response(
        200,
        {
            "entities": {
                "Q190050": {
                    "sitelinks": {},
                },
            },
        })

    client = movie_keywords.wikipedia.WikidataClient(session=mock_session)
    article_title, article_url = client.load_english_wikipedia_sitelink("Q190050")
    assert article_title is None
    assert article_url is None


def test_load_english_wikipedia_sitelink_by_imdb_id():
    """load_english_wikipedia_sitelink_by_imdb_id chains GraphQL and wbgetentities."""

    mock_session = mock.Mock()
    mock_session.post.return_value = _build_mock_response(
        200,
        {
            "data": {
                "itemByExternalId": {
                    "id": "Q190050",
                },
            },
        })
    mock_session.get.return_value = _build_mock_response(
        200,
        {
            "entities": {
                "Q190050": {
                    "sitelinks": {
                        "enwiki": {
                            "title": "Fight Club (film)",
                            "url": "https://en.wikipedia.org/wiki/Fight_Club_(film)",
                        },
                    },
                },
            },
        })

    client = movie_keywords.wikipedia.WikidataClient(session=mock_session)
    sitelink = client.load_english_wikipedia_sitelink_by_imdb_id("tt0137523")
    assert sitelink == {
        "wikidata_item_id": "Q190050",
        "article_title": "Fight Club (film)",
        "article_url": "https://en.wikipedia.org/wiki/Fight_Club_(film)",
    }


def test_find_plot_section_index_plot_heading():
    """find_plot_section_index matches Plot headings case-insensitively."""

    section_index = movie_keywords.wikipedia.find_plot_section_index([
        {"index": "1", "line": "Cast"},
        {"index": "2", "line": "Plot"},
    ])
    assert section_index == "2"


def test_find_plot_section_index_synopsis_fallback():
    """find_plot_section_index matches Synopsis when Plot is absent."""

    section_index = movie_keywords.wikipedia.find_plot_section_index([
        {"index": "1", "line": "Cast"},
        {"index": "3", "line": "SYNOPSIS"},
    ])
    assert section_index == "3"


def test_find_plot_section_index_no_match():
    """find_plot_section_index returns None when no plot-like heading exists."""

    section_index = movie_keywords.wikipedia.find_plot_section_index([
        {"index": "1", "line": "Cast"},
    ])
    assert section_index is None


def test_load_plot_plaintext_for_article_title():
    """load_plot_plaintext_for_article_title strips HTML from the plot section."""

    mock_session = mock.Mock()
    mock_session.get.side_effect = [
        _build_mock_response(
            200,
            {
                "parse": {
                    "sections": [
                        {"index": "2", "line": "Plot"},
                    ],
                },
            }),
        _build_mock_response(
            200,
            {
                "parse": {
                    "text": {
                        "*": "<p>The narrator is bored.</p>",
                    },
                },
            }),
    ]

    client = movie_keywords.wikipedia.WikipediaClient(session=mock_session)
    plot_plaintext = client.load_plot_plaintext_for_article_title("Fight Club (film)")
    assert plot_plaintext == "The narrator is bored."


def test_load_plot_plaintext_strips_wikipedia_section_chrome_and_style():
    """load_plot_plaintext_for_article_title omits headings, edit links, and style blocks."""

    mock_session = mock.Mock()
    mock_session.get.side_effect = [
        _build_mock_response(
            200,
            {
                "parse": {
                    "sections": [
                        {"index": "2", "line": "Plot"},
                    ],
                },
            }),
        _build_mock_response(
            200,
            {
                "parse": {
                    "text": {
                        "*": (
                            '<div class="mw-heading mw-heading2">'
                            '<h2 id="Plot">Plot</h2>'
                            '<span class="mw-editsection">[edit]</span>'
                            '</div>'
                            '<style>.hatnote{font-style:italic}</style>'
                            '<p>Plain plot text.</p>'
                        ),
                    },
                },
            }),
    ]

    client = movie_keywords.wikipedia.WikipediaClient(session=mock_session)
    plot_plaintext = client.load_plot_plaintext_for_article_title("Example (film)")
    assert plot_plaintext == "Plain plot text."


def test_strip_html_to_plaintext_preserves_paragraph_breaks():
    """_strip_html_to_plaintext keeps paragraph breaks from separate p elements."""

    html_fragment = (
        "<p>First paragraph.</p>"
        "<p>Second paragraph.</p>")

    plot_plaintext = movie_keywords.wikipedia._strip_html_to_plaintext(html_fragment)

    assert plot_plaintext == "First paragraph.\n\nSecond paragraph."


def test_load_plot_plaintext_for_article_title_preserves_paragraphs():
    """load_plot_plaintext_for_article_title keeps paragraph breaks between p elements."""

    mock_session = mock.Mock()
    mock_session.get.side_effect = [
        _build_mock_response(
            200,
            {
                "parse": {
                    "sections": [
                        {"index": "2", "line": "Plot"},
                    ],
                },
            }),
        _build_mock_response(
            200,
            {
                "parse": {
                    "text": {
                        "*": (
                            "<p>First paragraph.</p>"
                            "<p>Second paragraph.</p>"
                        ),
                    },
                },
            }),
    ]

    client = movie_keywords.wikipedia.WikipediaClient(session=mock_session)
    plot_plaintext = client.load_plot_plaintext_for_article_title("Example (film)")
    assert plot_plaintext == "First paragraph.\n\nSecond paragraph."


def test_load_plot_plaintext_for_article_title_none_title():
    """load_plot_plaintext_for_article_title returns None for a null title."""

    client = movie_keywords.wikipedia.WikipediaClient(session=mock.Mock())
    plot_plaintext = client.load_plot_plaintext_for_article_title(None)
    assert plot_plaintext is None
