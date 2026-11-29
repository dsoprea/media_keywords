import os

import media_keywords.config.subtitle_topic_lexicon


def resolve_topic_lexicons_directory_path():
    """Return absolute directory path containing asset/subtitle_topic_lexicons/."""

    search_directory_path = os.path.dirname(os.path.abspath(__file__))
    relative_directory_path = \
        media_keywords.config.subtitle_topic_lexicon.\
            TOPIC_LEXICONS_RELATIVE_DIRECTORY_PATH
    module_directory_path = search_directory_path

    while True:
        candidate_directory_path = os.path.join(
            search_directory_path,
            relative_directory_path)
        if os.path.isdir(candidate_directory_path):
            return candidate_directory_path

        parent_directory_path = os.path.dirname(search_directory_path)
        if parent_directory_path == search_directory_path:
            break

        search_directory_path = parent_directory_path

    raise FileNotFoundError(
        "topic lexicons directory not found; expected {relative_directory_path} "
        "under a parent of {module_directory_path}".format(
            relative_directory_path=relative_directory_path,
            module_directory_path=module_directory_path))


def load_topic_lexicon_tokens(category):
    """Load one topic lexicon file; return lowercase token strings."""

    try:
        lexicon_filename = \
            media_keywords.config.subtitle_topic_lexicon.\
                TOPIC_LEXICON_FILENAME_BY_CATEGORY[category]
    except KeyError as error:
        raise ValueError(
            "unsupported topic lexicon category {category!r}".format(
                category=category)) from error

    lexicons_directory_path = resolve_topic_lexicons_directory_path()
    lexicon_filepath = os.path.join(lexicons_directory_path, lexicon_filename)

    if not os.path.isfile(lexicon_filepath):
        raise FileNotFoundError(
            "topic lexicon file missing category={category} filepath={lexicon_filepath}".format(
                category=category,
                lexicon_filepath=lexicon_filepath))

    tokens = set()

    with open(lexicon_filepath, encoding="utf-8") as handle:
        for line in handle:
            token = line.strip().lower()
            if token == "" or token.startswith("#"):
                continue
            tokens.add(token)

    if len(tokens) == 0:
        raise ValueError(
            "topic lexicon file is empty category={category} filepath={lexicon_filepath}".format(
                category=category,
                lexicon_filepath=lexicon_filepath))

    return tokens