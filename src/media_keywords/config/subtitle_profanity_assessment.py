"""Threshold classifier config for rule-based profanity severity from scan overview."""

# Canonical words not listed in PROFANITY_WORD_TIER_BY_CANONICAL_WORD use this tier.
UNKNOWN_WORD_TIER = 1

THRESHOLDS_VERSION = "2026-11-29-v1"

# Weighted score and strong-token cutoffs map overview metrics to CONTENT_SEVERITY ordinals.
PROFANITY_RATING_MAX_SCORE_LOW_MEDIUM = 5
PROFANITY_RATING_MAX_SCORE_MEDIUM = 15
PROFANITY_RATING_MAX_SCORE_MEDIUM_HIGH = 80
PROFANITY_RATING_MAX_STRONG_TOKEN_COUNT_MEDIUM_HIGH = 10

PROFANITY_WORD_TIER_BY_CANONICAL_WORD = {
    "ass": 1,
    "bitch": 2,
    "bullshit": 2,
    "crap": 1,
    "cum": 3,
    "damn": 1,
    "fart": 1,
    "fuck": 3,
    "fucked": 3,
    "fucking": 3,
    "god": 1,
    "goddamn": 2,
    "hell": 1,
    "motherfucker": 4,
    "piss": 1,
    "prick": 2,
    "screw": 1,
    "shit": 2,
    "cocks": 3,
}

STRONG_PROFANITY_WORDS = frozenset({
    "cocks",
    "cum",
    "fuck",
    "fucked",
    "fucking",
    "motherfucker",
})