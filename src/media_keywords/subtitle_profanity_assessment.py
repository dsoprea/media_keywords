"""Rule-based profanity severity assessment from profanity report overview metrics."""

import media_keywords.config.keywords_llm
import media_keywords.config.subtitle_profanity_assessment


def compute_weighted_profanity_score(profanity_tallies):
    """Return tier-weighted profanity score from overview profanity tallies."""

    weighted_score = 0

    # Sum hit count times tier for each canonical word in the tally map.
    for canonical_word in profanity_tallies.keys():
        hit_count = profanity_tallies[canonical_word]
        try:
            tier = \
                media_keywords.config.subtitle_profanity_assessment.\
                    PROFANITY_WORD_TIER_BY_CANONICAL_WORD[canonical_word]
        except KeyError:
            tier = media_keywords.config.subtitle_profanity_assessment.UNKNOWN_WORD_TIER

        weighted_score = weighted_score + hit_count * tier

    return weighted_score


def compute_strong_profanity_token_count(profanity_tallies):
    """Return total hit count for words in the configured strong set."""

    strong_profanity_token_count = 0

    # Count only tallies whose canonical word is in STRONG_PROFANITY_WORDS.
    for canonical_word in profanity_tallies.keys():
        if canonical_word in \
                media_keywords.config.subtitle_profanity_assessment.STRONG_PROFANITY_WORDS:
            strong_profanity_token_count = \
                strong_profanity_token_count + profanity_tallies[canonical_word]

    return strong_profanity_token_count


def classify_profanity_rating_from_overview(overview):
    """Map overview metrics to one Common Sense Media-style severity ordinal."""

    total_profanity_hit_count = overview["total_profanity_hit_count"]

    # No dialogue hits yields the lowest ordinal.
    if total_profanity_hit_count == 0:
        return "low"

    profanity_tallies = overview["profanity_tallies"]
    weighted_profanity_score = compute_weighted_profanity_score(profanity_tallies)
    strong_profanity_token_count = \
        compute_strong_profanity_token_count(profanity_tallies)

    # Threshold chain uses weighted score and strong-token count from config cutoffs.
    if weighted_profanity_score <= \
            media_keywords.config.subtitle_profanity_assessment.\
                PROFANITY_RATING_MAX_SCORE_LOW_MEDIUM and \
            strong_profanity_token_count == 0:
        return "low-medium"
    elif weighted_profanity_score <= \
            media_keywords.config.subtitle_profanity_assessment.\
                PROFANITY_RATING_MAX_SCORE_MEDIUM and \
            strong_profanity_token_count == 0:
        return "medium"
    elif weighted_profanity_score <= \
            media_keywords.config.subtitle_profanity_assessment.\
                PROFANITY_RATING_MAX_SCORE_MEDIUM_HIGH and \
            strong_profanity_token_count <= \
                media_keywords.config.subtitle_profanity_assessment.\
                    PROFANITY_RATING_MAX_STRONG_TOKEN_COUNT_MEDIUM_HIGH:
        return "medium-high"
    else:
        return "high"


def build_profanity_assessment(overview):
    """Return assessment dict with profanity severity ordinal for report JSON."""

    profanity_rating = classify_profanity_rating_from_overview(overview)

    if profanity_rating not in \
            media_keywords.config.keywords_llm.CONTENT_SEVERITY_ORDINAL_WORDS:
        raise ValueError(
            "classify_profanity_rating_from_overview returned invalid profanity rating "
            "{profanity_rating!r}".format(
                profanity_rating=profanity_rating))

    return {
        "profanity": profanity_rating,
    }