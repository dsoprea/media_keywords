import argparse
import json
import sys

import movie_keywords.config.entrypoint.movie_keywords
import movie_keywords.config.keywords_llm
import movie_keywords.imdb_mpaa
import movie_keywords.keywords_llm
import movie_keywords.srt_cue
import movie_keywords.subtitle_dialogue


def build_argument_parser():
    """Build argparse for the movie_keywords command."""

    parser = argparse.ArgumentParser(
        prog=movie_keywords.config.entrypoint.movie_keywords.PROG_NAME,
        description=(
            "Extract tags (exclusively from asset/tags.txt), themes, and "
            "Common Sense Media-style positive and negative content notes "
            "from a scrubbed SubRip file via an LLM; optionally attach "
            "official IMDb MPAA fields"))

    parser.add_argument(
        "srt_filepath",
        help="Scrubbed SubRip filepath")
    parser.add_argument(
        "--imdb-id",
        metavar="IMDB_ID",
        help=(
            "IMDb title ID (tt… or digits); when set, load official "
            "mpaa_rating and mpaa_explanation from IMDb"))
    gemini_default_model_name = \
        movie_keywords.config.keywords_llm.DEFAULT_MODEL_NAME_BY_LLM_PROVIDER[
            movie_keywords.config.keywords_llm.LLM_PROVIDER_GEMINI]
    parser.add_argument(
        "--model",
        metavar="MODEL_NAME",
        help=(
            "Override the default model for the resolved LLM provider "
            "(Gemini default: {gemini_default_model_name})".format(
                gemini_default_model_name=gemini_default_model_name)))

    return parser


def main(argv=None):
    """Extract LLM keyword metadata from one scrubbed SubRip file."""

    parser = build_argument_parser()
    if argv is None:
        arguments = parser.parse_args()
    else:
        arguments = parser.parse_args(argv)

    # Load cues and build the contiguous dialogue body for the LLM attachment.
    sys.stderr.write(
        "loading SubRip cues from {srt_filepath}...\n".format(
            srt_filepath=arguments.srt_filepath))
    sys.stderr.flush()
    cue_records = movie_keywords.srt_cue.load_srt_cue_records_from_filepath(
        arguments.srt_filepath)

    sys.stderr.write("building contiguous dialogue text...\n")
    sys.stderr.flush()
    document_text = \
        movie_keywords.subtitle_dialogue.build_document_text_from_cue_records(
            cue_records)

    # Resolve provider, then run the Gemini upload + generate + parse path.
    sys.stderr.write("resolving LLM provider...\n")
    sys.stderr.flush()
    provider_name = movie_keywords.keywords_llm.resolve_llm_provider_name()
    model_name = movie_keywords.keywords_llm.resolve_llm_model_name(
        provider_name,
        arguments.model)

    if provider_name != movie_keywords.config.keywords_llm.LLM_PROVIDER_GEMINI:
        raise ValueError(
            "unsupported LLM provider {provider_name!r}".format(
                provider_name=provider_name))

    sys.stderr.write("creating Gemini client...\n")
    sys.stderr.flush()
    client = movie_keywords.keywords_llm.create_gemini_client()

    sys.stderr.write("resolving tags vocabulary filepath...\n")
    sys.stderr.flush()
    tags_vocabulary_filepath = \
        movie_keywords.keywords_llm.resolve_tags_vocabulary_filepath()

    sys.stderr.write("writing temporary dialogue attachment...\n")
    sys.stderr.flush()
    temporary_directory_path, document_txt_filepath = \
        movie_keywords.keywords_llm.write_temporary_dialogue_txt(document_text)

    try:
        sys.stderr.write("uploading dialogue attachment to Gemini...\n")
        sys.stderr.flush()
        uploaded_dialogue_file = movie_keywords.keywords_llm.upload_gemini_file(
            client,
            document_txt_filepath)

        sys.stderr.write(
            "uploading tags vocabulary attachment from {tags_vocabulary_filepath}...\n".format(
                tags_vocabulary_filepath=tags_vocabulary_filepath))
        sys.stderr.flush()
        uploaded_tags_vocabulary_file = \
            movie_keywords.keywords_llm.upload_gemini_file(
                client,
                tags_vocabulary_filepath)

        sys.stderr.write(
            "generating keywords with Gemini model {model_name}...\n".format(
                model_name=model_name))
        sys.stderr.flush()
        response_text = \
            movie_keywords.keywords_llm.generate_gemini_keywords_response_text(
                client,
                uploaded_dialogue_file,
                uploaded_tags_vocabulary_file,
                model_name)

        sys.stderr.write("parsing LLM JSON response...\n")
        sys.stderr.flush()
        response_record = \
            movie_keywords.keywords_llm.parse_keywords_llm_response_text(
                response_text)
    finally:
        movie_keywords.keywords_llm.remove_temporary_directory(
            temporary_directory_path)

    # Never keep LLM-invented MPAA keys; only IMDb may supply them.
    try:
        del response_record[
            movie_keywords.config.keywords_llm.RESPONSE_KEY_MPAA_RATING]
    except KeyError:
        pass

    try:
        del response_record[
            movie_keywords.config.keywords_llm.RESPONSE_KEY_MPAA_EXPLANATION]
    except KeyError:
        pass

    # Record the exact Gemini instruction text used for this run.
    response_record[
        movie_keywords.config.keywords_llm.RESPONSE_KEY_PROMPT] = \
        movie_keywords.config.keywords_llm.KEYWORDS_LLM_PROMPT

    # Official MPAA fields come only from IMDb when --imdb-id is supplied.
    if arguments.imdb_id is not None:
        sys.stderr.write(
            "loading official MPAA fields from IMDb id {imdb_id}...\n".format(
                imdb_id=arguments.imdb_id))
        sys.stderr.flush()
        mpaa_record = \
            movie_keywords.imdb_mpaa.load_official_mpaa_record_from_imdb_id(
                arguments.imdb_id)
        response_record.update(mpaa_record)

    sys.stderr.write("writing movie_keywords JSON to stdout...\n")
    sys.stderr.flush()
    json_text = json.dumps(
        response_record,
        ensure_ascii=False,
        indent=2,
        sort_keys=True)
    sys.stdout.write(json_text)
    sys.stdout.write("\n\n")
    sys.stdout.flush()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())