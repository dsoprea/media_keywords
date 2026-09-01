import argparse
import json
import sys

import movie_keywords.config.entrypoint.movie_keywords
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

    return parser


def main(argv=None):
    """Load movie indexable data from TMDB and print pretty JSON to stdout."""

    parser = build_argument_parser()
    if argv is None:
        arguments = parser.parse_args()
    else:
        arguments = parser.parse_args(argv)

    # Resolve the API key and load indexable movie data.

    tmdb_client = movie_keywords.tmdb_client.TmdbClient(
        api_key=movie_keywords.config.tmdb_client.TMDB_API_KEY)
    indexable_record = tmdb_client.load_movie_indexable_record(arguments.tmdb_id)

    # Serialize the record as indented JSON on stdout.

    output_text = json.dumps(
        indexable_record,
        indent=2,
        ensure_ascii=False)
    sys.stdout.write(output_text)
    sys.stdout.write("\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
