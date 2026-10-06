import argparse
import json
import sys

import movie_keywords.config.entrypoint.movie_keywords
import movie_keywords.config.plot_themes
import movie_keywords.config.tmdb_client
import movie_keywords.plot_tags
import movie_keywords.tmdb_client

_TMDB_BACKEND_NAME = "tmdb"


def build_argument_parser():
    """Build argparse for the movie_keywords command."""

    parser = argparse.ArgumentParser(
        prog=movie_keywords.config.entrypoint.movie_keywords.PROG_NAME,
        description=(
            "Retrieve title, release year, keywords, and English Wikipedia plot "
            "for movies and print compact JSON lines on stdout"))

    parser.add_argument(
        "--id",
        type=int,
        action="append",
        dest="movie_ids",
        help=(
            "Movie ID for the selected backend (repeat for multiple movies); "
            "if omitted, read whitespace-delimited IDs from redirected stdin"))
    parser.add_argument(
        "--tmdb-backend",
        action="store_true",
        help=(
            "Interpret --id and stdin tokens as TMDB movie IDs "
            "(default backend today; pass explicitly to stay compatible if the default changes)"))
    parser.add_argument(
        "--theme-score-threshold",
        type=float,
        default=movie_keywords.config.plot_themes.DEFAULT_THEME_SCORE_THRESHOLD,
        help="Minimum theme relevance score when filtering plot topics into themes (default: %(default)s; targets 5–10 themes)")
    parser.add_argument(
        "--tags",
        choices=movie_keywords.config.plot_themes.TAGS_SOURCE_CHOICES,
        default=movie_keywords.config.plot_themes.DEFAULT_TAGS_SOURCE,
        help="Tag candidate source: spaCy POS and noun phrases (pos_tagging_and_noun_phrases_spacy, default), plot-derived unigrams (ngrams), movielens, or an embedded reference vocabulary")

    return parser


def resolve_movie_backend(parser, arguments):
    """Return the movie ID backend for this invocation."""

    if arguments.tmdb_backend:
        return _TMDB_BACKEND_NAME

    return _TMDB_BACKEND_NAME


def load_movie_ids_from_redirected_stdin():
    """Return movie IDs parsed from whitespace-delimited redirected stdin."""

    if sys.stdin.isatty():
        message = (
            "stdin must be redirected when --id is omitted; "
            "pipe or redirect whitespace-delimited movie IDs")
        raise ValueError(message)

    stdin_text = sys.stdin.read()
    token_texts = stdin_text.split()

    if len(token_texts) < 1:
        message = "no movie IDs on stdin"
        raise ValueError(message)

    movie_ids = []

    for token_text in token_texts:
        try:
            movie_ids.append(int(token_text))
        except ValueError as error:
            message = "invalid movie ID on stdin: {token_text}".format(
                token_text=token_text)
            raise ValueError(message) from error

    return movie_ids


def resolve_movie_ids(parser, arguments):
    """Return movie IDs from --id flags or redirected stdin."""

    if arguments.movie_ids is not None and len(arguments.movie_ids) > 0:
        return arguments.movie_ids

    try:
        return load_movie_ids_from_redirected_stdin()
    except ValueError as error:
        parser.error(str(error))


def main(argv=None):
    """Load movie indexable data and print compact JSON lines to stdout."""

    parser = build_argument_parser()
    if argv is None:
        arguments = parser.parse_args()
    else:
        arguments = parser.parse_args(argv)

    movie_backend = resolve_movie_backend(parser, arguments)
    movie_ids = resolve_movie_ids(parser, arguments)
    theme_score_threshold = arguments.theme_score_threshold
    tags_source = arguments.tags

    if movie_backend != _TMDB_BACKEND_NAME:
        parser.error(
            "unsupported movie backend: {movie_backend}".format(
                movie_backend=movie_backend))

    # Load spaCy and KeyBERT once for all movies in this process.

    sys.stderr.write("loading spaCy and KeyBERT models...\n")
    movie_keywords.plot_tags.load_spacy_english_model()
    movie_keywords.plot_tags.load_keybert_model()

    tmdb_client = movie_keywords.tmdb_client.TmdbClient(
        api_key=movie_keywords.config.tmdb_client.TMDB_API_KEY)

    for tmdb_id in movie_ids:

        sys.stderr.write(
            "loading TMDB movie {tmdb_id}...\n".format(
                tmdb_id=tmdb_id))
        indexable_record = tmdb_client.load_movie_indexable_record(
            tmdb_id,
            theme_score_threshold=theme_score_threshold,
            tags_source=tags_source)
        output_text = json.dumps(
            indexable_record,
            ensure_ascii=False)
        sys.stdout.write(output_text)
        sys.stdout.write("\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
