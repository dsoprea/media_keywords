"""Constants for Wikipedia plot theme phrase extraction."""

DEFAULT_THEME_SCORE_THRESHOLD = 0.01
DERIVED_THEME_SCORE_THRESHOLD = 0.12
INTERNAL_EXTRACTION_CAP = 150
KEYPHRASE_NGRAM_RANGE = (2, 5)
MIN_CONTENT_TOKEN_LENGTH = 5
THEME_METHOD_CHOICES = (
    "keybert",
    "dependent",
)
DEFAULT_THEME_METHOD = "keybert"
POS_TAGGING_AND_NOUN_PHRASES_SPACY_TAGS_SOURCE = "pos_tagging_and_noun_phrases_spacy"
DEFAULT_TAGS_SOURCE = POS_TAGGING_AND_NOUN_PHRASES_SPACY_TAGS_SOURCE
DEFAULT_THEME_TAGS_SOURCE = "ngrams"
TAGS_SOURCE_CHOICES = (
    "movielens",
    "ngrams",
    POS_TAGGING_AND_NOUN_PHRASES_SPACY_TAGS_SOURCE,
    "harvard_general_inquirer",
    "open_images",
    "schema_org",
    "unesco",
)
TAGS_SOURCE_FOR_THEME_TAGGING_BY_TAGS_SOURCE = {
    POS_TAGGING_AND_NOUN_PHRASES_SPACY_TAGS_SOURCE: "movielens",
}
THEME_PHRASE_EDGE_TOKENS = (
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "he",
    "her",
    "his",
    "if",
    "in",
    "is",
    "it",
    "its",
    "of",
    "on",
    "or",
    "she",
    "so",
    "that",
    "the",
    "their",
    "them",
    "they",
    "this",
    "to",
    "was",
    "were",
    "which",
    "who",
    "with",
)
THEME_PHRASE_FRAGMENT_LEADING_TOKENS = (
    "comprised",
    "fashioned",
    "spreading",
)
THEME_PHRASE_WEAK_TOKENS = (
    "ago",
    "also",
    "another",
    "becomes",
    "eventually",
    "film",
    "first",
    "later",
    "many",
    "named",
    "never",
    "next",
    "once",
    "only",
    "other",
    "plot",
    "same",
    "several",
    "since",
    "some",
    "story",
    "such",
    "then",
    "there",
    "these",
    "they",
    "those",
    "turns",
    "very",
    "when",
    "where",
    "while",
    "years",
)
THEME_PHRASE_STOP_PHRASES = (
    "as well",
    "at first",
    "by then",
    "even though",
    "in order",
    "long time",
    "more than",
    "one day",
    "same time",
    "years later",
)
