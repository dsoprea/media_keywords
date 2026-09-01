"""Wikidata and English Wikipedia API clients for film article and plot resolution."""

import html.parser
import logging
import re

import requests

import movie_keywords.config.wikimedia

_LOGGER = logging.getLogger(__name__)

_PLOT_SECTION_HEADINGS_CASEFOLDED = frozenset(
    heading.casefold()
    for heading in movie_keywords.config.wikimedia.PLOT_SECTION_HEADINGS)


def _build_item_by_external_id_graphql_query(imdb_id):
    return """
query {{
  itemByExternalId(property: "P345", externalId: "{imdb_id}") {{
    ... on Item {{
      id
    }}
    ... on ExternalIdNonUnique {{
      items
    }}
  }}
}}
""".format(imdb_id=imdb_id)


_SKIP_HTML_TAG_NAMES = frozenset(("style", "script"))
_BLOCK_BREAK_END_TAG_NAMES = frozenset(("p", "div", "li", "blockquote"))
_LINE_BREAK_START_TAG_NAMES = frozenset(("br",))


def _build_class_tokens_from_html_attrs(attrs):
    for attribute_name, attribute_value in attrs:
        if attribute_name == "class":
            return attribute_value.split()

    return []


def _should_skip_html_element(tag_name, attrs):
    if tag_name in _SKIP_HTML_TAG_NAMES:
        return True

    class_tokens = _build_class_tokens_from_html_attrs(attrs)
    if "mw-editsection" in class_tokens:
        return True

    for class_token in class_tokens:
        if class_token == "mw-heading" or class_token.startswith("mw-heading"):
            return True

    return False


class _HtmlToPlaintextParser(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self._parts = []
        self._skip_tag_stack = []

    def handle_starttag(self, tag, attrs):
        if _should_skip_html_element(tag, attrs):
            self._skip_tag_stack.append(tag)
            return

        if tag in _LINE_BREAK_START_TAG_NAMES:
            self._parts.append("\n")

    def handle_endtag(self, tag):
        if self._skip_tag_stack and self._skip_tag_stack[-1] == tag:
            self._skip_tag_stack.pop()
            return

        if tag in _BLOCK_BREAK_END_TAG_NAMES:
            self._parts.append("\n\n")

    def handle_data(self, data):
        if self._skip_tag_stack:
            return

        self._parts.append(data)

    def get_plaintext(self):
        return "".join(self._parts)


def _normalize_plot_plaintext(plaintext):
    """Collapse intra-paragraph whitespace while preserving paragraph breaks."""

    paragraph_texts = []

    for paragraph_text in re.split(r"\n\s*\n+", plaintext):
        normalized_paragraph_text = re.sub(r"\s+", " ", paragraph_text).strip()

        if normalized_paragraph_text != "":
            paragraph_texts.append(normalized_paragraph_text)

    return "\n\n".join(paragraph_texts)


def _strip_html_to_plaintext(html_fragment):
    parser = _HtmlToPlaintextParser()
    parser.feed(html_fragment)
    return _normalize_plot_plaintext(parser.get_plaintext())


def find_plot_section_index(sections):
    """Return the Wikipedia section index for the first plot-like heading, or None."""

    for section in sections:
        try:
            section_line = section["line"]
        except KeyError:
            continue

        normalized_line = section_line.strip().casefold()
        if normalized_line not in _PLOT_SECTION_HEADINGS_CASEFOLDED:
            continue

        try:
            return section["index"]
        except KeyError:
            continue

    return None


class WikidataClient:
    """Resolve Wikidata items and en.wikipedia sitelinks from IMDb movie IDs."""

    def __init__(self, session=None):
        self._session = session
        if session is None:
            self._session = requests.Session()
            self._session.headers["User-Agent"] = movie_keywords.config.wikimedia.USER_AGENT

    def resolve_wikidata_item_id_by_imdb_id(self, imdb_id):
        """Return a Wikidata item ID (Q…) for an IMDb tt ID, or None when not found."""

        graphql_query = _build_item_by_external_id_graphql_query(imdb_id)
        response = self._session.post(
            movie_keywords.config.wikimedia.WIKIDATA_WBGRAPHQL_API_URL,
            json={
                "query": graphql_query,
            },
            timeout=30)

        if response.status_code != 200:
            _LOGGER.warning(
                "Wikidata wbgraphql returned status {status_code} for imdb_id={imdb_id}".format(
                    status_code=response.status_code,
                    imdb_id=imdb_id))
            return None

        response_json = response.json()
        try:
            item_by_external_id = response_json["data"]["itemByExternalId"]
        except KeyError:
            _LOGGER.warning(
                "Wikidata wbgraphql response missing data.itemByExternalId for imdb_id={imdb_id}".format(
                    imdb_id=imdb_id))
            return None

        try:
            return item_by_external_id["id"]
        except KeyError:
            pass

        try:
            item_ids = item_by_external_id["items"]
        except KeyError:
            return None

        if not item_ids:
            return None

        # ExternalIdNonUnique: use the first listed item (documented choice).
        return item_ids[0]

    def load_english_wikipedia_sitelink(self, wikidata_item_id):
        """Return en.wikipedia title and URL for a Wikidata item, or None for each missing field."""

        response = self._session.get(
            movie_keywords.config.wikimedia.WIKIDATA_API_URL,
            params={
                "action": "wbgetentities",
                "ids": wikidata_item_id,
                "props": "sitelinks/urls",
                "sites": "enwiki",
                "format": "json",
            },
            timeout=30)

        if response.status_code != 200:
            _LOGGER.warning(
                "Wikidata wbgetentities returned status {status_code} for item_id={item_id}".format(
                    status_code=response.status_code,
                    item_id=wikidata_item_id))
            return None, None

        response_json = response.json()
        try:
            entities = response_json["entities"]
            entity = entities[wikidata_item_id]
            sitelinks = entity["sitelinks"]
            enwiki_sitelink = sitelinks["enwiki"]
        except KeyError:
            return None, None

        article_title = None
        try:
            article_title = enwiki_sitelink["title"]
        except KeyError:
            pass

        article_url = None
        try:
            article_url = enwiki_sitelink["url"]
        except KeyError:
            pass

        return article_title, article_url

    def load_english_wikipedia_sitelink_by_imdb_id(self, imdb_id):
        """Resolve Wikidata item ID and en.wikipedia sitelink from an IMDb tt ID."""

        wikidata_item_id = self.resolve_wikidata_item_id_by_imdb_id(imdb_id)
        if wikidata_item_id is None:
            return {
                "wikidata_item_id": None,
                "article_title": None,
                "article_url": None,
            }

        article_title, article_url = self.load_english_wikipedia_sitelink(wikidata_item_id)
        return {
            "wikidata_item_id": wikidata_item_id,
            "article_title": article_title,
            "article_url": article_url,
        }


class WikipediaClient:
    """Load plot plaintext from English Wikipedia film articles."""

    def __init__(self, session=None):
        self._session = session
        if session is None:
            self._session = requests.Session()
            self._session.headers["User-Agent"] = movie_keywords.config.wikimedia.USER_AGENT

    def load_plot_plaintext_for_article_title(self, article_title):
        """Return plot plaintext for an en.wikipedia article title, or None when unavailable."""

        if article_title is None:
            return None

        sections_response = self._session.get(
            movie_keywords.config.wikimedia.WIKIPEDIA_API_URL,
            params={
                "action": "parse",
                "prop": "sections",
                "page": article_title,
                "format": "json",
            },
            timeout=30)

        if sections_response.status_code != 200:
            _LOGGER.warning(
                "Wikipedia parse sections returned status {status_code} for page={page}".format(
                    status_code=sections_response.status_code,
                    page=article_title))
            return None

        sections_json = sections_response.json()
        try:
            sections = sections_json["parse"]["sections"]
        except KeyError:
            return None

        plot_section_index = find_plot_section_index(sections)
        if plot_section_index is None:
            return None

        text_response = self._session.get(
            movie_keywords.config.wikimedia.WIKIPEDIA_API_URL,
            params={
                "action": "parse",
                "prop": "text",
                "page": article_title,
                "section": plot_section_index,
                "disabletoc": "1",
                "format": "json",
            },
            timeout=30)

        if text_response.status_code != 200:
            _LOGGER.warning(
                "Wikipedia parse text returned status {status_code} for page={page} section={section}".format(
                    status_code=text_response.status_code,
                    page=article_title,
                    section=plot_section_index))
            return None

        text_json = text_response.json()
        try:
            html_fragment = text_json["parse"]["text"]["*"]
        except KeyError:
            return None

        plaintext = _strip_html_to_plaintext(html_fragment)
        if plaintext == "":
            return None

        return plaintext
