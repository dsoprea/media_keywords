import argparse

import media_keywords.config.entrypoint.media_keywords
import media_keywords.entrypoint.assess
import media_keywords.entrypoint.keywords
import media_keywords.entrypoint.profanity


def build_argument_parser():
    """Build argparse for the media_keywords command."""

    parser = argparse.ArgumentParser(
        prog=media_keywords.config.entrypoint.media_keywords.PROG_NAME,
        description="Movie metadata tooling from scrubbed subtitle dialogue")

    subparsers = parser.add_subparsers(
        dest="subcommand",
        required=True,
        help="Available subcommands")

    media_keywords.entrypoint.keywords.register_keywords_subcommand(
        subparsers)
    media_keywords.entrypoint.profanity.register_profanity_subcommand(
        subparsers)
    media_keywords.entrypoint.assess.register_assess_subcommand(
        subparsers)

    return parser


def main(argv=None):
    """Dispatch media_keywords subcommands."""

    parser = build_argument_parser()
    if argv is None:
        arguments = parser.parse_args()
    else:
        arguments = parser.parse_args(argv)

    if arguments.subcommand == "keywords":
        return media_keywords.entrypoint.keywords.run_keywords(arguments)

    if arguments.subcommand == "profanity":
        return media_keywords.entrypoint.profanity.run_profanity(arguments)

    if arguments.subcommand == "assess":
        return media_keywords.entrypoint.assess.run_assess(arguments)

    raise ValueError(
        "unsupported subcommand {subcommand!r}".format(
            subcommand=arguments.subcommand))


if __name__ == "__main__":
    raise SystemExit(main())