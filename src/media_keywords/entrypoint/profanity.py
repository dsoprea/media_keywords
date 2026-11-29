import argparse
import sys

import media_keywords.config.entrypoint.media_keywords
import media_keywords.srt_cue
import media_keywords.subtitle_profanity


def register_profanity_subcommand(subparsers):
    """Register the profanity subcommand on the media_keywords root parser."""

    profanity_parser = subparsers.add_parser(
        "profanity",
        description="Detect profanity in a scrubbed SubRip file",
        help="Detect profanity in scrubbed SubRip dialogue")

    profanity_parser.add_argument(
        "srt_filepath",
        help="Scrubbed SubRip filepath")
    profanity_parser.add_argument(
        "--table",
        action="store_true",
        help="Print profane cues as a table sorted by time offset")

    return profanity_parser


def build_argument_parser():
    """Build argparse for media_keywords profanity."""

    parser = argparse.ArgumentParser(
        prog="{prog_name} profanity".format(
            prog_name=media_keywords.config.entrypoint.media_keywords.PROG_NAME),
        description="Detect profanity in a scrubbed SubRip file")

    parser.add_argument(
        "srt_filepath",
        help="Scrubbed SubRip filepath")
    parser.add_argument(
        "--table",
        action="store_true",
        help="Print profane cues as a table sorted by time offset")

    return parser


def run_profanity(arguments):
    """Detect profanity in one scrubbed SubRip file."""

    # Load cues, then scan once with a stderr tqdm bar for word totals and hits.
    cue_records = media_keywords.srt_cue.load_srt_cue_records_from_filepath(
        arguments.srt_filepath)
    word_counts_by_profanity_word, profanity_cue_records = \
        media_keywords.subtitle_profanity.scan_profanity_from_cue_records(
            cue_records,
            show_progress=True)

    # Table mode lists each profane cue by offset; default stdout is one JSON report.
    if arguments.table:
        table_text = media_keywords.subtitle_profanity.format_profanity_cue_records_table(
            profanity_cue_records)
        sys.stdout.write(table_text)
        sys.stdout.write("\n\n")
        sys.stdout.flush()

        return 0

    profanity_report = media_keywords.subtitle_profanity.build_profanity_report(
        word_counts_by_profanity_word,
        profanity_cue_records,
        cue_records)
    report_json_text = media_keywords.subtitle_profanity.format_profanity_report_json(
        profanity_report)
    sys.stdout.write(report_json_text)
    sys.stdout.flush()

    return 0


def main(argv=None):
    """Parse argv and run profanity detection."""

    parser = build_argument_parser()
    if argv is None:
        arguments = parser.parse_args()
    else:
        arguments = parser.parse_args(argv)

    return run_profanity(arguments)


if __name__ == "__main__":
    raise SystemExit(main())