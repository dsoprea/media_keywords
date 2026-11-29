import argparse
import json
import os
import sys

import media_keywords.config.entrypoint.assess
import media_keywords.config.entrypoint.media_keywords
import media_keywords.config.keywords_llm
import media_keywords.entrypoint.keywords
import media_keywords.srt_cue
import media_keywords.subtitle_assess_report
import media_keywords.subtitle_profanity


def is_ephemeral_assess_input_filepath(input_filepath):
    """Return True when assess should generate this input in memory instead of reading a file."""

    return \
        input_filepath == \
        media_keywords.config.entrypoint.assess.ASSESS_EPHEMERAL_INPUT_SENTINEL


def register_assess_subcommand(subparsers):
    """Register the assess subcommand on the media_keywords root parser."""

    assess_parser = subparsers.add_parser(
        "assess",
        description="Combine SRT, keywords JSON, and profanity JSON into audience assessment",
        help="Assess audience from keywords and profanity JSON plus SRT")

    assess_parser.add_argument(
        "srt_filepath",
        help="Scrubbed SubRip filepath used to produce the keywords and profanity JSON")
    assess_parser.add_argument(
        "keywords_filepath",
        help=(
            "JSON filepath from media_keywords keywords stdout, or "
            "{ephemeral_sentinel} to generate keywords in memory via Gemini".format(
                ephemeral_sentinel=\
                    media_keywords.config.entrypoint.assess.ASSESS_EPHEMERAL_INPUT_SENTINEL)))
    assess_parser.add_argument(
        "profanity_filepath",
        help=(
            "JSON filepath from media_keywords profanity stdout, or "
            "{ephemeral_sentinel} to scan profanity in memory from the SRT".format(
                ephemeral_sentinel=\
                    media_keywords.config.entrypoint.assess.ASSESS_EPHEMERAL_INPUT_SENTINEL)))

    return assess_parser


def build_argument_parser():
    """Build argparse for media_keywords assess."""

    parser = argparse.ArgumentParser(
        prog="{prog_name} assess".format(
            prog_name=media_keywords.config.entrypoint.media_keywords.PROG_NAME),
        description="Combine SRT, keywords JSON, and profanity JSON into audience assessment")

    parser.add_argument(
        "srt_filepath",
        help="Scrubbed SubRip filepath used to produce the keywords and profanity JSON")
    parser.add_argument(
        "keywords_filepath",
        help=(
            "JSON filepath from media_keywords keywords stdout, or "
            "{ephemeral_sentinel} to generate keywords in memory via Gemini".format(
                ephemeral_sentinel=\
                    media_keywords.config.entrypoint.assess.ASSESS_EPHEMERAL_INPUT_SENTINEL)))
    parser.add_argument(
        "profanity_filepath",
        help=(
            "JSON filepath from media_keywords profanity stdout, or "
            "{ephemeral_sentinel} to scan profanity in memory from the SRT".format(
                ephemeral_sentinel=\
                    media_keywords.config.entrypoint.assess.ASSESS_EPHEMERAL_INPUT_SENTINEL)))

    return parser


def load_json_object_from_filepath(json_filepath):
    """Load one JSON object from a filepath; raise when missing or invalid."""

    if not os.path.isfile(json_filepath):
        raise FileNotFoundError(
            "JSON file not found filepath={json_filepath}".format(
                json_filepath=json_filepath))

    with open(json_filepath, encoding="utf-8") as handle:
        payload = json.load(handle)

    if not isinstance(payload, dict):
        raise ValueError(
            "JSON root must be an object filepath={json_filepath}".format(
                json_filepath=json_filepath))

    return payload


def validate_keywords_record(keywords_record, keywords_filepath):
    """Validate keywords JSON shape required by assess."""

    if media_keywords.config.keywords_llm.RESPONSE_KEY_TAGS not in keywords_record:
        raise ValueError(
            "keywords JSON missing required key {key!r} filepath={keywords_filepath}".format(
                key=media_keywords.config.keywords_llm.RESPONSE_KEY_TAGS,
                keywords_filepath=keywords_filepath))

    if media_keywords.config.keywords_llm.RESPONSE_KEY_THEMES not in keywords_record:
        raise ValueError(
            "keywords JSON missing required key {key!r} filepath={keywords_filepath}".format(
                key=media_keywords.config.keywords_llm.RESPONSE_KEY_THEMES,
                keywords_filepath=keywords_filepath))

    tags = keywords_record[media_keywords.config.keywords_llm.RESPONSE_KEY_TAGS]
    themes = keywords_record[media_keywords.config.keywords_llm.RESPONSE_KEY_THEMES]

    if not isinstance(tags, list):
        raise ValueError(
            "keywords JSON tags must be an array filepath={keywords_filepath}".format(
                keywords_filepath=keywords_filepath))

    if not isinstance(themes, list):
        raise ValueError(
            "keywords JSON themes must be an array filepath={keywords_filepath}".format(
                keywords_filepath=keywords_filepath))


def validate_profanity_record(profanity_record, profanity_filepath):
    """Validate profanity JSON shape required by assess."""

    if "overview" not in profanity_record:
        raise ValueError(
            "profanity JSON missing overview filepath={profanity_filepath}".format(
                profanity_filepath=profanity_filepath))

    if "instances" not in profanity_record:
        raise ValueError(
            "profanity JSON missing instances filepath={profanity_filepath}".format(
                profanity_filepath=profanity_filepath))

    if not isinstance(profanity_record["instances"], list):
        raise ValueError(
            "profanity JSON instances must be an array filepath={profanity_filepath}".format(
                profanity_filepath=profanity_filepath))


def run_assess(arguments):
    """Load inputs and print assess JSON on stdout."""

    sys.stderr.write(
        "loading SubRip cues from {srt_filepath}...\n".format(
            srt_filepath=arguments.srt_filepath))
    cue_records = media_keywords.srt_cue.load_srt_cue_records_from_filepath(
        arguments.srt_filepath)

    if is_ephemeral_assess_input_filepath(arguments.keywords_filepath):

        sys.stderr.write(
            "generating keywords in memory ({ephemeral_sentinel}); requires GEMINI_API_SECRET...\n".format(
                ephemeral_sentinel=\
                    media_keywords.config.entrypoint.assess.ASSESS_EPHEMERAL_INPUT_SENTINEL))
        keywords_record = \
            media_keywords.entrypoint.keywords.build_keywords_record_from_cue_records(
                cue_records)
    else:
        sys.stderr.write(
            "loading keywords JSON from {keywords_filepath}...\n".format(
                keywords_filepath=arguments.keywords_filepath))
        keywords_record = load_json_object_from_filepath(arguments.keywords_filepath)

    validate_keywords_record(keywords_record, arguments.keywords_filepath)

    if is_ephemeral_assess_input_filepath(arguments.profanity_filepath):

        sys.stderr.write(
            "generating profanity in memory ({ephemeral_sentinel})...\n".format(
                ephemeral_sentinel=\
                    media_keywords.config.entrypoint.assess.ASSESS_EPHEMERAL_INPUT_SENTINEL))
        profanity_record = \
            media_keywords.subtitle_profanity.build_profanity_record_from_cue_records(
                cue_records,
                show_progress=True)
    else:
        sys.stderr.write(
            "loading profanity JSON from {profanity_filepath}...\n".format(
                profanity_filepath=arguments.profanity_filepath))
        profanity_record = load_json_object_from_filepath(arguments.profanity_filepath)

    validate_profanity_record(profanity_record, arguments.profanity_filepath)

    sys.stderr.write("building assess report...\n")
    assess_report = media_keywords.subtitle_assess_report.build_assess_report(
        cue_records,
        keywords_record,
        profanity_record)

    json_text = json.dumps(
        assess_report,
        ensure_ascii=False,
        indent=2,
        sort_keys=True)
    sys.stdout.write(json_text)
    sys.stdout.write("\n")
    sys.stdout.flush()

    return 0


def main(argv=None):
    """Parse argv and run assess."""

    parser = build_argument_parser()
    if argv is None:
        arguments = parser.parse_args()
    else:
        arguments = parser.parse_args(argv)

    return run_assess(arguments)


if __name__ == "__main__":
    raise SystemExit(main())