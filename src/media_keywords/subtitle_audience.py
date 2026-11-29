import media_keywords.config.keywords_llm
import media_keywords.config.subtitle_audience_rules
import media_keywords.config.subtitle_topic_assessment


def build_ordinal_rank_lookup():
    """Return map from CONTENT_SEVERITY ordinal word to numeric rank."""

    rank_lookup = {}
    rank = 0

    for ordinal_word in media_keywords.config.keywords_llm.CONTENT_SEVERITY_ORDINAL_WORDS:
        rank_lookup[ordinal_word] = rank
        rank = rank + 1

    return rank_lookup


def get_factor_ordinal_rank(ordinal_word):
    """Return numeric rank for one factor ordinal; raise when unknown."""

    rank_lookup = build_ordinal_rank_lookup()

    try:
        return rank_lookup[ordinal_word]
    except KeyError as error:
        raise ValueError(
            "unsupported factor ordinal {ordinal_word!r}".format(
                ordinal_word=ordinal_word)) from error


def content_negative_nudges_adults(keywords_record):
    """Return True when keywords content_negative warrants an adult audience nudge."""

    minimum_rank = \
        media_keywords.config.subtitle_audience_rules.\
            CONTENT_NEGATIVE_RATING_ADULT_NUDGE_MINIMUM_RANK
    categories = \
        media_keywords.config.subtitle_audience_rules.\
            CONTENT_NEGATIVE_CATEGORY_NAMES_FOR_ADULT_NUDGE

    for content_item in keywords_record.get("content_negative", []):
        if content_item["category"] not in categories:
            continue

        rating_rank = get_factor_ordinal_rank(content_item["rating"])
        if rating_rank >= minimum_rank:
            return True

    return False


def derive_audience_from_assessment_context(
        factor_ordinals,
        violence_overview,
        sexuality_overview,
        substances_overview,
        child_audience_overview,
        readability_metadata,
        tag_hits_metadata,
        content_negative_nudges_adults_flag):
    """Return children, families, or adults from factors and supplemental metadata."""

    profanity_rank = get_factor_ordinal_rank(factor_ordinals["profanity"])
    violence_rank = get_factor_ordinal_rank(factor_ordinals["violence"])
    sexuality_rank = get_factor_ordinal_rank(factor_ordinals["sexuality"])
    substances_rank = get_factor_ordinal_rank(factor_ordinals["substances"])

    medium_high_rank = \
        media_keywords.config.subtitle_audience_rules.FACTOR_ORDINAL_RANK_MEDIUM_HIGH
    medium_rank = \
        media_keywords.config.subtitle_audience_rules.FACTOR_ORDINAL_RANK_MEDIUM
    low_medium_rank = \
        media_keywords.config.subtitle_audience_rules.FACTOR_ORDINAL_RANK_LOW_MEDIUM

    topic_ranks = (violence_rank, sexuality_rank, substances_rank)
    max_topic_rank = max(topic_ranks)

    if max_topic_rank >= medium_high_rank:
        return media_keywords.config.subtitle_audience_rules.AUDIENCE_ADULTS

    if content_negative_nudges_adults_flag or tag_hits_metadata["adult_leaning_tag_present"]:
        return media_keywords.config.subtitle_audience_rules.AUDIENCE_ADULTS

    if max_topic_rank >= medium_rank and profanity_rank >= medium_high_rank:
        return media_keywords.config.subtitle_audience_rules.AUDIENCE_ADULTS

    if max_topic_rank >= medium_rank:
        return media_keywords.config.subtitle_audience_rules.AUDIENCE_ADULTS

    all_factors_low = (
        profanity_rank <= low_medium_rank
        and violence_rank <= low_medium_rank
        and sexuality_rank <= low_medium_rank
        and substances_rank <= low_medium_rank)
    no_adult_topic_hits = (
        violence_overview["total_hit_count"] == 0
        and sexuality_overview["total_hit_count"] == 0
        and substances_overview["total_hit_count"] == 0)

    child_signal_strong = (
        child_audience_overview["hits_per_thousand_words"]
        >= media_keywords.config.subtitle_audience_rules.\
            CHILD_AUDIENCE_HITS_PER_THOUSAND_WORDS_MINIMUM)
    readability_child_band = (
        readability_metadata["flesch_kincaid_grade"]
        <= media_keywords.config.subtitle_audience_rules.\
            FLESCH_KINCAID_GRADE_CHILD_BAND_MAXIMUM)

    if (
            all_factors_low
            and no_adult_topic_hits
            and child_signal_strong
            and readability_child_band):
        return media_keywords.config.subtitle_audience_rules.AUDIENCE_CHILDREN

    if tag_hits_metadata["child_leaning_tag_present"] and all_factors_low and no_adult_topic_hits:
        return media_keywords.config.subtitle_audience_rules.AUDIENCE_CHILDREN

    if all_factors_low and max_topic_rank <= medium_rank:
        return media_keywords.config.subtitle_audience_rules.AUDIENCE_FAMILIES

    return media_keywords.config.subtitle_audience_rules.AUDIENCE_ADULTS