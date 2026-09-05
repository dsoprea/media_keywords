"""Embedded reference vocabulary tag lists for theme candidate scoring."""

import movie_keywords.config.harvard_general_inquirer_tags
import movie_keywords.config.movielens_tags
import movie_keywords.config.open_images_tags
import movie_keywords.config.schema_org_tags
import movie_keywords.config.unesco_tags

EMBEDDED_VOCABULARY_TAGS_SOURCE_CHOICES = (
    "movielens",
    "harvard_general_inquirer",
    "open_images",
    "schema_org",
    "unesco",
)

EMBEDDED_VOCABULARY_TAGS_BY_SOURCE = {
    "movielens": movie_keywords.config.movielens_tags.MOVIELENS_TAGS,
    "harvard_general_inquirer": \
        movie_keywords.config.harvard_general_inquirer_tags.HARVARD_GENERAL_INQUIRER_TAGS,
    "open_images": movie_keywords.config.open_images_tags.OPEN_IMAGES_TAGS,
    "schema_org": movie_keywords.config.schema_org_tags.SCHEMA_ORG_TAGS,
    "unesco": movie_keywords.config.unesco_tags.UNESCO_TAGS,
}
