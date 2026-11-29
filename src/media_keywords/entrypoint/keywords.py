import json
import sys

import media_keywords.config.keywords_llm
import media_keywords.imdb_mpaa
import media_keywords.keywords_llm
import media_keywords.srt_cue
import media_keywords.subtitle_dialogue


def register_keywords_subcommand(subparsers):
    """Register the keywords subcommand on the media_keywords root parser."""

    keywords_parser = subparsers.add_parser(
        "keywords",
        description=(
            "Extract tags (exclusively from asset/tags.txt), themes, and "
            "Common Sense Media-style positive and negative content notes "
            "from a scrubbed SubRip file via an LLM; optionally attach "
            "official IMDb MPAA fields"),
        help=(
            "Extract LLM-backed tags, themes, and content notes from "
            "scrubbed SubRip dialogue"))

    keywords_parser.add_argument(
        "srt_filepath",
        help="Scrubbed SubRip filepath")
    keywords_parser.add_argument(
        "--imdb-id",
        metavar="IMDB_ID",
        help=(
            "IMDb title ID (tt… or digits); when set, load official "
            "mpaa_rating and mpaa_explanation from IMDb"))
    gemini_default_model_name = \
        media_keywords.config.keywords_llm.DEFAULT_MODEL_NAME_BY_LLM_PROVIDER[
            media_keywords.config.keywords_llm.LLM_PROVIDER_GEMINI]
    keywords_parser.add_argument(
        "--model",
        metavar="MODEL_NAME",
        help=(
            "Override the default model for the resolved LLM provider "
            "(Gemini default: {gemini_default_model_name})".format(
                gemini_default_model_name=gemini_default_model_name)))

    return keywords_parser


def build_keywords_record_from_cue_records(cue_records, imdb_id=None, model=None):
    """Call Gemini for tags and themes from parsed cue records; return keywords JSON dict."""

    sys.stderr.write("building contiguous dialogue text...\n")
    sys.stderr.flush()
    document_text = \
        media_keywords.subtitle_dialogue.build_document_text_from_cue_records(
            cue_records)

    # Resolve provider, then run the Gemini upload + generate + parse path.
    sys.stderr.write("resolving LLM provider...\n")
    sys.stderr.flush()
    provider_name = media_keywords.keywords_llm.resolve_llm_provider_name()
    model_name = media_keywords.keywords_llm.resolve_llm_model_name(
        provider_name,
        model)

    if provider_name != media_keywords.config.keywords_llm.LLM_PROVIDER_GEMINI:
        raise ValueError(
            "unsupported LLM provider {provider_name!r}".format(
                provider_name=provider_name))

    sys.stderr.write("creating Gemini client...\n")
    sys.stderr.flush()
    client = media_keywords.keywords_llm.create_gemini_client()

    sys.stderr.write("resolving tags vocabulary filepath...\n")
    sys.stderr.flush()
    tags_vocabulary_filepath = \
        media_keywords.keywords_llm.resolve_tags_vocabulary_filepath()

    sys.stderr.write("writing temporary dialogue attachment...\n")
    sys.stderr.flush()
    temporary_directory_path, document_txt_filepath = \
        media_keywords.keywords_llm.write_temporary_dialogue_txt(document_text)

    try:
        sys.stderr.write("uploading dialogue attachment to Gemini...\n")
        sys.stderr.flush()
        uploaded_dialogue_file = media_keywords.keywords_llm.upload_gemini_file(
            client,
            document_txt_filepath)

        sys.stderr.write(
            "uploading tags vocabulary attachment from {tags_vocabulary_filepath}...\n".format(
                tags_vocabulary_filepath=tags_vocabulary_filepath))
        sys.stderr.flush()
        uploaded_tags_vocabulary_file = \
            media_keywords.keywords_llm.upload_gemini_file(
                client,
                tags_vocabulary_filepath)

        sys.stderr.write(
            "generating keywords with Gemini model {model_name}...\n".format(
                model_name=model_name))
        sys.stderr.flush()
        response_text = \
            media_keywords.keywords_llm.generate_gemini_keywords_response_text(
                client,
                uploaded_dialogue_file,
                uploaded_tags_vocabulary_file,
                model_name)

        sys.stderr.write("parsing LLM JSON response...\n")
        sys.stderr.flush()
        response_record = \
            media_keywords.keywords_llm.parse_keywords_llm_response_text(
                response_text)
    finally:
        media_keywords.keywords_llm.remove_temporary_directory(
            temporary_directory_path)

    # Never keep LLM-invented MPAA keys; only IMDb may supply them.
    try:
        del response_record[
            media_keywords.config.keywords_llm.RESPONSE_KEY_MPAA_RATING]
    except KeyError:
        pass

    try:
        del response_record[
            media_keywords.config.keywords_llm.RESPONSE_KEY_MPAA_EXPLANATION]
    except KeyError:
        pass

    response_record[
        media_keywords.config.keywords_llm.RESPONSE_KEY_PROMPT] = \
        media_keywords.config.keywords_llm.KEYWORDS_LLM_PROMPT

    if imdb_id is not None:
        sys.stderr.write(
            "loading official MPAA fields from IMDb id {imdb_id}...\n".format(
                imdb_id=imdb_id))
        sys.stderr.flush()
        mpaa_record = \
            media_keywords.imdb_mpaa.load_official_mpaa_record_from_imdb_id(
                imdb_id)
        response_record.update(mpaa_record)

    return response_record


def run_keywords(arguments):
    """Extract LLM keyword metadata from one scrubbed SubRip file."""

    sys.stderr.write(
        "loading SubRip cues from {srt_filepath}...\n".format(
            srt_filepath=arguments.srt_filepath))
    sys.stderr.flush()
    cue_records = media_keywords.srt_cue.load_srt_cue_records_from_filepath(
        arguments.srt_filepath)

    response_record = build_keywords_record_from_cue_records(
        cue_records,
        imdb_id=arguments.imdb_id,
        model=arguments.model)

    sys.stderr.write("writing media_keywords JSON to stdout...\n")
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