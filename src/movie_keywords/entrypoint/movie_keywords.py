import argparse
import json
import sys

import movie_keywords.config.entrypoint.movie_keywords
import movie_keywords.config.plot_themes
import movie_keywords.config.tmdb_client
import movie_keywords.tmdb_client


def build_argument_parser():
    """Build argparse for the movie_keywords command."""

    parser = argparse.ArgumentParser(
        prog=movie_keywords.config.entrypoint.movie_keywords.PROG_NAME,
        description=(
            "Retrieve title, release year, keywords, and English Wikipedia plot "
            "for a TMDB movie and print them as pretty JSON"))

    parser.add_argument(
        "tmdb_id",
        type=int,
        help="TMDB movie ID")
    parser.add_argument(
        "--theme",
        choices=movie_keywords.config.plot_themes.THEME_METHOD_CHOICES,
        default=movie_keywords.config.plot_themes.DEFAULT_THEME_METHOD,
        help="Theme extraction method (default: %(default)s)")
    parser.add_argument(
        "--theme-score-threshold",
        type=float,
        default=movie_keywords.config.plot_themes.DEFAULT_THEME_SCORE_THRESHOLD,
        help="Minimum theme relevance score (default: %(default)s)")
    parser.add_argument(
        "--tags",
        choices=movie_keywords.config.plot_themes.TAGS_SOURCE_CHOICES,
        default=movie_keywords.config.plot_themes.DEFAULT_TAGS_SOURCE,
        help="Tag candidate source: spaCy POS and noun phrases (pos_tagging_and_noun_phrases_spacy, default), plot-derived n-grams (ngrams), movielens, or an embedded reference vocabulary")
    parser.add_argument(
        "--theme-tags",
        choices=movie_keywords.config.plot_themes.TAGS_SOURCE_CHOICES,
        default=movie_keywords.config.plot_themes.DEFAULT_THEME_TAGS_SOURCE,
        help="Theme candidate source (default: ngrams plot multi-word phrases; --theme applies)")

    return parser


def main(argv=None):
    """Load movie indexable data from TMDB and print pretty JSON to stdout."""

    parser = build_argument_parser()
    if argv is None:
        arguments = parser.parse_args()
    else:
        arguments = parser.parse_args(argv)

    tmdb_client = movie_keywords.tmdb_client.TmdbClient(
        api_key=movie_keywords.config.tmdb_client.TMDB_API_KEY)
    tmdb_id = arguments.tmdb_id
    theme_method = arguments.theme
    theme_score_threshold = arguments.theme_score_threshold
    tags_source = arguments.tags
    theme_tags_source = arguments.theme_tags

    # Load TMDB title, year, keywords, and IMDb ID.

    sys.stderr.write(
        "loading TMDB movie {tmdb_id}...\n".format(
            tmdb_id=tmdb_id))
    movie_data = tmdb_client.load_tmdb_movie_data(tmdb_id)

    wikipedia_result = None
    plot_plaintext = None
    tags = None
    themes = None
    imdb_id = movie_data["imdb_id"]

    # Resolve Wikidata and English Wikipedia when TMDB provides an IMDb ID.

    if imdb_id is not None:
        sys.stderr.write(
            "resolving Wikidata and English Wikipedia for {imdb_id}...\n".format(
                imdb_id=imdb_id))
        sitelink = tmdb_client.load_english_wikipedia_sitelink_by_imdb_id(imdb_id)
        article_title = None
        try:
            article_title = sitelink["article_title"]
        except KeyError:
            pass

        if article_title is not None:
            sys.stderr.write(
                "loading Wikipedia plot for {article_title}...\n".format(
                    article_title=article_title))
            plot_plaintext = tmdb_client.load_plot_plaintext_for_article_title(article_title)

        wikipedia_result = movie_keywords.tmdb_client.build_wikipedia_result(
            imdb_id,
            sitelink,
            plot_plaintext)

    # Extract plot-derived tags and themes when Wikipedia plot text is available.

    if plot_plaintext is not None:
        sys.stderr.write("extracting plot tags...\n")
        tags = tmdb_client.load_plot_tag_texts(
            plot_plaintext,
            tags_source,
            theme_score_threshold)
        sys.stderr.write(
            "extracting plot themes (method={theme_method})...\n".format(
                theme_method=theme_method))
        themes = tmdb_client.load_plot_theme_texts(
            plot_plaintext,
            theme_method,
            theme_score_threshold,
            tags_source,
            theme_tags_source)

    indexable_record = {
        "title": movie_data["title"],
        "year": movie_data["year"],
        "human_keywords": movie_data["human_keywords"],
        "derived_tags": tags,
        "themes": themes,
        "wikipedia": wikipedia_result,
    }

    # Serialize the record as indented JSON on stdout.

    sys.stderr.write("writing JSON to stdout...\n")
    output_text = json.dumps(
        indexable_record,
        indent=2,
        ensure_ascii=False)
    sys.stdout.write(output_text)
    sys.stdout.write("\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
