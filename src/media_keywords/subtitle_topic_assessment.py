"""Rule-based topic severity ordinals from topic overview metrics."""

import media_keywords.config.keywords_llm
import media_keywords.config.subtitle_topic_assessment


def compute_weighted_topic_score(topic_tallies):
    """Return tier-weighted score from topic tallies."""

    weighted_score = 0

    for token in topic_tallies.keys():
        hit_count = topic_tallies[token]
        try:
            tier = \
                media_keywords.config.subtitle_topic_assessment.\
                    TOPIC_WORD_TIER_BY_TOKEN[token]
        except KeyError:
            tier = media_keywords.config.subtitle_topic_assessment.UNKNOWN_TOPIC_WORD_TIER

        weighted_score = weighted_score + hit_count * tier

    return weighted_score


def classify_topic_rating_from_overview(overview):
    """Map topic overview metrics to one CONTENT_SEVERITY ordinal."""

    total_hit_count = overview["total_hit_count"]

    if total_hit_count == 0:
        return "low"

    hits_per_thousand_words = overview["hits_per_thousand_words"]
    weighted_topic_score = compute_weighted_topic_score(overview["tallies"])

    if weighted_topic_score <= \
            media_keywords.config.subtitle_topic_assessment.\
                TOPIC_RATING_MAX_WEIGHTED_SCORE_LOW_MEDIUM and \
            hits_per_thousand_words <= \
                media_keywords.config.subtitle_topic_assessment.\
                    TOPIC_RATING_MAX_HITS_PER_THOUSAND_WORDS_LOW_MEDIUM:
        return "low-medium"
    elif total_hit_count < \
            media_keywords.config.subtitle_topic_assessment.\
                TOPIC_RATING_MIN_HIT_COUNT_MEDIUM and \
            hits_per_thousand_words <= \
                media_keywords.config.subtitle_topic_assessment.\
                    TOPIC_RATING_MAX_HITS_PER_THOUSAND_WORDS_MEDIUM:
        return "low-medium"
    elif weighted_topic_score <= \
            media_keywords.config.subtitle_topic_assessment.\
                TOPIC_RATING_MAX_WEIGHTED_SCORE_MEDIUM and \
            hits_per_thousand_words <= \
                media_keywords.config.subtitle_topic_assessment.\
                    TOPIC_RATING_MAX_HITS_PER_THOUSAND_WORDS_MEDIUM:
        return "medium"
    elif total_hit_count >= \
            media_keywords.config.subtitle_topic_assessment.\
                TOPIC_RATING_MIN_HIT_COUNT_HIGH or \
            hits_per_thousand_words > \
                media_keywords.config.subtitle_topic_assessment.\
                    TOPIC_RATING_MAX_HITS_PER_THOUSAND_WORDS_MEDIUM_HIGH:
        return "high"
    elif total_hit_count >= \
            media_keywords.config.subtitle_topic_assessment.\
                TOPIC_RATING_MIN_HIT_COUNT_MEDIUM_HIGH or \
            weighted_topic_score > \
                media_keywords.config.subtitle_topic_assessment.\
                    TOPIC_RATING_MAX_WEIGHTED_SCORE_MEDIUM_HIGH:
        return "medium-high"
    else:
        return "medium-high"