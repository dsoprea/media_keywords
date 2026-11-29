import argparse

import movie_keywords.config.entrypoint.movie_keywords
import movie_keywords.entrypoint.keywords
import movie_keywords.entrypoint.profanity


def build_argument_parser():
    """Build argparse for the movie_keywords command."""

    parser = argparse.ArgumentParser(
        prog=movie_keywords.config.entrypoint.movie_keywords.PROG_NAME,
        description="Movie metadata tooling from scrubbed subtitle dialogue")

    subparsers = parser.add_subparsers(
        dest="subcommand",
        required=True,
        help="Available subcommands")

    movie_keywords.entrypoint.keywords.register_keywords_subcommand(
        subparsers)
    movie_keywords.entrypoint.profanity.register_profanity_subcommand(
        subparsers)

    return parser


def main(argv=None):
    """Dispatch movie_keywords subcommands."""

    parser = build_argument_parser()
    if argv is None:
        arguments = parser.parse_args()
    else:
        arguments = parser.parse_args(argv)

    if arguments.subcommand == "keywords":
        return movie_keywords.entrypoint.keywords.run_keywords(arguments)

    if arguments.subcommand == "profanity":
        return movie_keywords.entrypoint.profanity.run_profanity(arguments)

    raise ValueError(
        "unsupported subcommand {subcommand!r}".format(
            subcommand=arguments.subcommand))


if __name__ == "__main__":
    raise SystemExit(main())