import argparse
import json
import os
import sys

import movie_keywords.config.entrypoint.movie_keywords
import movie_keywords.config.subtitle_profanity
import movie_keywords.srt_cue
import movie_keywords.subtitle_profanity


def register_profanity_subcommand(subparsers):
    """Register the profanity subcommand on the movie_keywords root parser."""

    profanity_parser = subparsers.add_parser(
        "profanity",
        description="Detect profanity in a scrubbed SubRip file",
        help="Detect profanity in scrubbed SubRip dialogue")

    profanity_parser.add_argument(
        "srt_filepath",
        help="Scrubbed SubRip filepath")
    profanity_parser.add_argument(
        "--output-path",
        metavar="OUTPUT_DIRECTORY_PATH",
        help="Write profanity cue records to OUTPUT_PATH/profanity.jsonl")
    profanity_parser.add_argument(
        "--table",
        action="store_true",
        help="Print profane cues as a table sorted by time offset")

    return profanity_parser


def build_argument_parser():
    """Build argparse for movie_keywords profanity."""

    parser = argparse.ArgumentParser(
        prog="{prog_name} profanity".format(
            prog_name=movie_keywords.config.entrypoint.movie_keywords.PROG_NAME),
        description="Detect profanity in a scrubbed SubRip file")

    parser.add_argument(
        "srt_filepath",
        help="Scrubbed SubRip filepath")
    parser.add_argument(
        "--output-path",
        metavar="OUTPUT_DIRECTORY_PATH",
        help="Write profanity cue records to OUTPUT_PATH/profanity.jsonl")
    parser.add_argument(
        "--table",
        action="store_true",
        help="Print profane cues as a table sorted by time offset")

    return parser


def run_profanity(arguments):
    """Detect profanity in one scrubbed SubRip file."""

    # Load cues, then scan once with a stderr tqdm bar for word totals and hits.
    cue_records = movie_keywords.srt_cue.load_srt_cue_records_from_filepath(
        arguments.srt_filepath)
    word_counts_by_profanity_word, profanity_cue_records = \
        movie_keywords.subtitle_profanity.scan_profanity_from_cue_records(
            cue_records,
            show_progress=True)

    # Optional JSONL side output for downstream tooling.
    if arguments.output_path is not None:
        os.makedirs(arguments.output_path, exist_ok=True)
        profanity_jsonl_filepath = os.path.join(
            arguments.output_path,
            movie_keywords.config.subtitle_profanity.PROFANITY_JSONL_FILENAME)
        jsonl_text = movie_keywords.subtitle_profanity.format_profanity_cue_records_jsonl(
            profanity_cue_records)

        with open(profanity_jsonl_filepath, "w", encoding="utf-8") as handle:
            handle.write(jsonl_text)

    # Table mode lists each profane cue by offset; default is word-count JSON.
    if arguments.table:
        table_text = movie_keywords.subtitle_profanity.format_profanity_cue_records_table(
            profanity_cue_records)
        sys.stdout.write(table_text)
        sys.stdout.write("\n\n")
        sys.stdout.flush()

        return 0

    json_text = json.dumps(
        word_counts_by_profanity_word,
        ensure_ascii=False,
        indent=2,
        sort_keys=True)
    sys.stdout.write(json_text)
    sys.stdout.write("\n\n")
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