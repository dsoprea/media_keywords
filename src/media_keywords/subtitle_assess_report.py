import media_keywords.config.keywords_llm
import media_keywords.subtitle_audience
import media_keywords.subtitle_profanity_assessment
import media_keywords.subtitle_readability
import media_keywords.subtitle_tag_hits
import media_keywords.subtitle_temporal
import media_keywords.subtitle_topic_assessment
import media_keywords.subtitle_topic_lexicon
import media_keywords.subtitle_topic_scan


def build_metadata_profanity_from_profanity_record(profanity_record):
    """Return metadata.profanity from profanity JSON overview and instances."""

    overview = dict(profanity_record["overview"])
    profanity_temporal = \
        media_keywords.subtitle_temporal.build_profanity_temporal_fields_from_instances(
            profanity_record["instances"])

    if overview.get("first_profanity_start_seconds") is None:
        overview["first_profanity_start_seconds"] = profanity_temporal["first_profanity_seconds"]

    return overview


def resolve_profanity_factor_ordinal(profanity_record):
    """Return profanity factor ordinal from profanity JSON assessment or overview."""

    try:
        assessment = profanity_record["assessment"]
        return assessment["profanity"]
    except KeyError:
        profanity_assessment = \
            media_keywords.subtitle_profanity_assessment.build_profanity_assessment(
                profanity_record["overview"])
        return profanity_assessment["profanity"]


def build_topic_metadata_and_cue_records(cue_records, category):
    """Scan one topic category on SRT cues; return overview and hit cue records."""

    lexicon_tokens = media_keywords.subtitle_topic_lexicon.load_topic_lexicon_tokens(
        category)
    word_counts_by_token, topic_cue_records = \
        media_keywords.subtitle_topic_scan.scan_topic_lexicon_from_cue_records(
            cue_records,
            lexicon_tokens)
    overview = media_keywords.subtitle_topic_scan.build_topic_overview(
        cue_records,
        word_counts_by_token,
        topic_cue_records)

    return overview, topic_cue_records


def build_assess_report(cue_records, keywords_record, profanity_record):
    """Build assess stdout JSON with assessment and metadata top-level keys."""

    violence_overview, violence_cue_records = build_topic_metadata_and_cue_records(
        cue_records,
        "violence")
    sexuality_overview, sexuality_cue_records = build_topic_metadata_and_cue_records(
        cue_records,
        "sexuality")
    substances_overview, substances_cue_records = build_topic_metadata_and_cue_records(
        cue_records,
        "substances")

    child_lexicon_tokens = media_keywords.subtitle_topic_lexicon.load_topic_lexicon_tokens(
        "child_audience")
    child_word_counts, child_cue_records = \
        media_keywords.subtitle_topic_scan.scan_topic_lexicon_from_cue_records(
            cue_records,
            child_lexicon_tokens)
    child_audience_overview = media_keywords.subtitle_topic_scan.build_topic_overview(
        cue_records,
        child_word_counts,
        child_cue_records)

    readability_metadata = \
        media_keywords.subtitle_readability.build_readability_metadata_from_cue_records(
            cue_records)

    dialogue_tag_tallies = \
        media_keywords.subtitle_tag_hits.count_dialogue_tag_hits_from_cue_records(
            cue_records)
    keywords_tag_rule_fields = \
        media_keywords.subtitle_tag_hits.evaluate_keywords_tag_rules(keywords_record)
    tag_hits_metadata = {
        "dialogue_tallies": dialogue_tag_tallies,
        "keywords_tags_matched_rules": \
            keywords_tag_rule_fields["keywords_tags_matched_rules"],
        "adult_leaning_tag_present": \
            keywords_tag_rule_fields["adult_leaning_tag_present"],
        "child_leaning_tag_present": \
            keywords_tag_rule_fields["child_leaning_tag_present"],
    }

    total_subtitle_duration_seconds = violence_overview["total_subtitle_duration_seconds"]
    profanity_temporal = \
        media_keywords.subtitle_temporal.build_profanity_temporal_fields_from_instances(
            profanity_record["instances"])
    adult_topic_temporal = \
        media_keywords.subtitle_temporal.build_adult_topic_temporal_fields(
            violence_cue_records,
            sexuality_cue_records,
            substances_cue_records,
            total_subtitle_duration_seconds)
    temporal_metadata = dict(profanity_temporal)
    temporal_metadata.update(adult_topic_temporal)

    factor_ordinals = {
        "profanity": resolve_profanity_factor_ordinal(profanity_record),
        "violence": media_keywords.subtitle_topic_assessment.classify_topic_rating_from_overview(
            violence_overview),
        "sexuality": media_keywords.subtitle_topic_assessment.classify_topic_rating_from_overview(
            sexuality_overview),
        "substances": media_keywords.subtitle_topic_assessment.classify_topic_rating_from_overview(
            substances_overview),
    }

    for factor_name in factor_ordinals.keys():
        ordinal_word = factor_ordinals[factor_name]
        if ordinal_word not in media_keywords.config.keywords_llm.CONTENT_SEVERITY_ORDINAL_WORDS:
            raise ValueError(
                "invalid factor ordinal factor={factor_name} ordinal={ordinal_word!r}".format(
                    factor_name=factor_name,
                    ordinal_word=ordinal_word))

    content_negative_nudges_adults_flag = \
        media_keywords.subtitle_audience.content_negative_nudges_adults(keywords_record)
    audience_value = media_keywords.subtitle_audience.derive_audience_from_assessment_context(
        factor_ordinals,
        violence_overview,
        sexuality_overview,
        substances_overview,
        child_audience_overview,
        readability_metadata,
        tag_hits_metadata,
        content_negative_nudges_adults_flag)

    assess_report = {
        "assessment": {
            "derived": {
                "audience": audience_value,
            },
            "factors": factor_ordinals,
        },
        "metadata": {
            "child_audience": child_audience_overview,
            "profanity": build_metadata_profanity_from_profanity_record(profanity_record),
            "readability": readability_metadata,
            "sexuality": sexuality_overview,
            "substances": substances_overview,
            "tag_hits": tag_hits_metadata,
            "temporal": temporal_metadata,
            "violence": violence_overview,
        },
    }

    return assess_report