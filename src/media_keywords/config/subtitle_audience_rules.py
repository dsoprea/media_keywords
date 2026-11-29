"""Audience derivation rules for assess stdout assessment.derived.audience."""

AUDIENCE_CHILDREN = "children"
AUDIENCE_FAMILIES = "families"
AUDIENCE_ADULTS = "adults"

AUDIENCE_VALUES = (
    AUDIENCE_CHILDREN,
    AUDIENCE_FAMILIES,
    AUDIENCE_ADULTS,
)

# Factor ordinals at or above this rank trigger adult audience (see ordinal_rank helper).
FACTOR_ORDINAL_RANK_MEDIUM_HIGH = 3
FACTOR_ORDINAL_RANK_MEDIUM = 2
FACTOR_ORDINAL_RANK_LOW_MEDIUM = 1
FACTOR_ORDINAL_RANK_LOW = 0

# Child-audience scan: minimum hits-per-thousand-words to treat as meaningful child targeting signal.
CHILD_AUDIENCE_HITS_PER_THOUSAND_WORDS_MINIMUM = 0.25

# Readability bands (Flesch–Kincaid grade); weak priors only.
FLESCH_KINCAID_GRADE_CHILD_BAND_MAXIMUM = 6.0
FLESCH_KINCAID_GRADE_ADULT_BAND_MINIMUM = 10.0

# Keywords tags matched against these sets (case-insensitive, exact tag string).
ADULT_LEANING_TAGS = frozenset({
    "assassin",
    "crime",
    "guns",
    "horror",
    "murder",
    "organized crime",
    "revenge",
    "serial killer",
    "sex",
    "shootout",
    "thriller",
    "war",
})

CHILD_LEANING_TAGS = frozenset({
    "children",
    "family",
    "school",
})

# content_negative ratings at or above this rank nudge toward adults.
CONTENT_NEGATIVE_RATING_ADULT_NUDGE_MINIMUM_RANK = 3

CONTENT_NEGATIVE_CATEGORY_NAMES_FOR_ADULT_NUDGE = frozenset({
    "Violence & Scariness",
    "Sex, Romance & Nudity",
    "Drinking, Drugs & Smoking",
})