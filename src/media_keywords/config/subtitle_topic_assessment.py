"""Threshold classifier config for violence, sexuality, and substances topic scans."""

THRESHOLDS_VERSION = "2026-11-29-v1"

TOPIC_CATEGORY_NAMES = (
    "violence",
    "sexuality",
    "substances",
)

# Hits-per-thousand-words cutoffs for topic factor ordinals (zero hits always maps to low).
TOPIC_RATING_MAX_HITS_PER_THOUSAND_WORDS_LOW_MEDIUM = 0.15
TOPIC_RATING_MAX_HITS_PER_THOUSAND_WORDS_MEDIUM = 0.4
TOPIC_RATING_MAX_HITS_PER_THOUSAND_WORDS_MEDIUM_HIGH = 1.0

# Absolute hit counts that can elevate rating when density is borderline.
TOPIC_RATING_MIN_HIT_COUNT_MEDIUM = 3
TOPIC_RATING_MIN_HIT_COUNT_MEDIUM_HIGH = 8
TOPIC_RATING_MIN_HIT_COUNT_HIGH = 15

TOPIC_WORD_TIER_BY_TOKEN = {
    "murder": 3,
    "kill": 3,
    "torture": 3,
    "rape": 3,
    "gun": 2,
    "shoot": 2,
    "opium": 2,
    "heroin": 2,
    "cocaine": 2,
    "nude": 2,
    "naked": 2,
}

UNKNOWN_TOPIC_WORD_TIER = 1

TOPIC_RATING_MAX_WEIGHTED_SCORE_LOW_MEDIUM = 4
TOPIC_RATING_MAX_WEIGHTED_SCORE_MEDIUM = 12
TOPIC_RATING_MAX_WEIGHTED_SCORE_MEDIUM_HIGH = 30