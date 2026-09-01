"""Tag-adjacent theme phrase extraction from Wikipedia plot plaintext."""

import re

import movie_keywords.config.plot_tags
import movie_keywords.config.plot_themes
import movie_keywords.plot_tags

_CONTRACTION_FRAGMENT_TAG_PATTERN = re.compile(
    r"^[a-z]{2,5}(?:n|t|re|ve|ll|d)$")
_DIGIT_TOKEN_PATTERN = re.compile(
    r"\d")
_TOKEN_PATTERN = re.compile(
    r"[a-z]+")


def _phrase_looks_like_title_case_name(phrase_text, pseudo_cue_records):
    """Return True when phrase_text appears title-cased as a name in plot text."""

    phrase_tokens = phrase_text.strip().lower().split()

    if len(phrase_tokens) != 2:
        return False

    title_case_phrase_pattern = re.compile(
        r"\b{first_token} {second_token}\b".format(
            first_token=re.escape(phrase_tokens[0].capitalize()),
            second_token=re.escape(phrase_tokens[1].capitalize())))

    for pseudo_cue_record in pseudo_cue_records:
        if title_case_phrase_pattern.search(pseudo_cue_record["text"]) is not None:
            return True

    return False


def _phrase_has_edge_stop_token(phrase_tokens):
    """Return True when the phrase starts or ends with a prose function word."""

    if phrase_tokens[0] in movie_keywords.config.plot_themes.THEME_PHRASE_EDGE_TOKENS:
        return True

    if phrase_tokens[-1] in movie_keywords.config.plot_themes.THEME_PHRASE_EDGE_TOKENS:
        return True

    return False


def _is_valid_theme_phrase(
        phrase_text,
        proper_noun_tokens,
        pseudo_cue_records):
    """Return True when phrase_text looks like a general 2-word theme phrase."""

    normalized_phrase_text = phrase_text.strip().lower()
    phrase_tokens = normalized_phrase_text.split()
    keyphrase_ngram_range = movie_keywords.config.plot_themes.KEYPHRASE_NGRAM_RANGE

    if len(phrase_tokens) < keyphrase_ngram_range[0]:
        return False

    if len(phrase_tokens) > keyphrase_ngram_range[1]:
        return False

    if normalized_phrase_text in movie_keywords.config.plot_themes.THEME_PHRASE_STOP_PHRASES:
        return False

    if phrase_tokens[0] in movie_keywords.config.plot_themes.THEME_PHRASE_FRAGMENT_LEADING_TOKENS:
        return False

    if phrase_tokens[0] == phrase_tokens[1]:
        return False

    if _phrase_has_edge_stop_token(phrase_tokens):
        return False

    if _phrase_looks_like_title_case_name(normalized_phrase_text, pseudo_cue_records):
        return False

    if _DIGIT_TOKEN_PATTERN.search(normalized_phrase_text) is not None:
        return False

    has_content_length_token = False
    non_stop_word_token_count = 0

    for phrase_token in phrase_tokens:
        if len(phrase_token) < 2:
            return False

        if not phrase_token.isalpha():
            return False

        if phrase_token in proper_noun_tokens:
            return False

        if phrase_token in movie_keywords.config.plot_themes.THEME_PHRASE_WEAK_TOKENS:
            return False

        if phrase_token in movie_keywords.config.plot_tags.PROFANITY_THEME_TAG_STOP_WORDS:
            return False

        if len(phrase_token) <= 4 \
                and _CONTRACTION_FRAGMENT_TAG_PATTERN.match(phrase_token) is not None:
            return False

        if phrase_token not in movie_keywords.config.plot_tags.THEME_TAG_STOP_WORDS:
            non_stop_word_token_count = non_stop_word_token_count + 1

        if len(phrase_token) >= movie_keywords.config.plot_themes.MIN_CONTENT_TOKEN_LENGTH:
            has_content_length_token = True

    if non_stop_word_token_count == 0:
        return False

    if not has_content_length_token:
        return False

    return True


def _phrase_tokens_are_contiguous_subsequence(inner_phrase_tokens, outer_phrase_tokens):
    """Return True when inner_phrase_tokens appear in order inside outer_phrase_tokens."""

    if len(inner_phrase_tokens) >= len(outer_phrase_tokens):
        return False

    outer_index = 0

    for inner_token in inner_phrase_tokens:
        while outer_index < len(outer_phrase_tokens) \
                and outer_phrase_tokens[outer_index] != inner_token:
            outer_index = outer_index + 1

        if outer_index >= len(outer_phrase_tokens):
            return False

        outer_index = outer_index + 1

    return True


def _drop_subsumed_phrases(phrase_score_pairs):
    """Drop shorter phrases that are subsumed by a higher-scoring phrase."""

    sorted_phrase_score_pairs = sorted(
        phrase_score_pairs,
        key=lambda phrase_score_pair: phrase_score_pair[1],
        reverse=True)
    kept_phrase_score_pairs = []

    for phrase_text, phrase_score in sorted_phrase_score_pairs:
        phrase_tokens = phrase_text.strip().lower().split()
        is_subsumed = False

        for kept_phrase_text, _kept_phrase_score in kept_phrase_score_pairs:
            kept_phrase_tokens = kept_phrase_text.strip().lower().split()

            if _phrase_tokens_are_contiguous_subsequence(
                    phrase_tokens,
                    kept_phrase_tokens):
                is_subsumed = True
                break

        if not is_subsumed:
            kept_phrase_score_pairs.append((phrase_text, phrase_score))

    return kept_phrase_score_pairs


def _build_tag_score_by_text(pseudo_cue_records):
    """Return tag scores keyed by normalized tag text."""

    plot_plaintext = "\n\n".join(
        pseudo_cue_record["text"] for pseudo_cue_record in pseudo_cue_records)
    tag_score_pairs = movie_keywords.plot_tags.extract_tags_from_plot_plaintext(
        plot_plaintext,
        top_n=movie_keywords.config.plot_themes.TAG_SEED_COUNT)
    tag_score_by_text = {}

    for tag_text, tag_score in tag_score_pairs:
        tag_score_by_text[tag_text.strip().lower()] = float(tag_score)

    return tag_score_by_text


def _build_tag_adjacent_phrase_score_pairs(
        tagging_paragraph_texts,
        tag_score_by_text,
        proper_noun_tokens,
        pseudo_cue_records):
    """Return scored 2-word phrases adjacent in paragraphs and touching a tag seed."""

    paragraph_count_by_phrase = {}
    tag_seed_texts = set(tag_score_by_text.keys())

    for tagging_paragraph_text in tagging_paragraph_texts:
        paragraph_tokens = _TOKEN_PATTERN.findall(tagging_paragraph_text.lower())
        seen_phrases_in_paragraph = set()

        for token_index in range(len(paragraph_tokens) - 1):
            first_token = paragraph_tokens[token_index]
            second_token = paragraph_tokens[token_index + 1]
            phrase_text = "{first_token} {second_token}".format(
                first_token=first_token,
                second_token=second_token)

            if first_token not in tag_seed_texts \
                    and second_token not in tag_seed_texts:
                continue

            if not _is_valid_theme_phrase(
                    phrase_text,
                    proper_noun_tokens,
                    pseudo_cue_records):
                continue

            if phrase_text in seen_phrases_in_paragraph:
                continue

            seen_phrases_in_paragraph.add(phrase_text)

            if phrase_text not in paragraph_count_by_phrase:
                paragraph_count_by_phrase[phrase_text] = 0

            paragraph_count_by_phrase[phrase_text] = \
                paragraph_count_by_phrase[phrase_text] + 1

    phrase_score_pairs = []

    for phrase_text, paragraph_count in paragraph_count_by_phrase.items():
        if paragraph_count < movie_keywords.config.plot_themes.MIN_PHRASE_PARAGRAPH_FREQUENCY:
            continue

        phrase_tokens = phrase_text.split()
        tag_score_total = 0.0

        for phrase_token in phrase_tokens:
            try:
                tag_score_total = tag_score_total + tag_score_by_text[phrase_token]
            except KeyError:
                pass

        phrase_score = float(paragraph_count) * (tag_score_total + 0.1)
        phrase_score_pairs.append((phrase_text, phrase_score))

    phrase_score_pairs.sort(
        key=lambda phrase_score_pair: phrase_score_pair[1],
        reverse=True)

    return phrase_score_pairs


def extract_themes_from_plot_plaintext(
        plot_plaintext,
        top_n=movie_keywords.config.plot_themes.DEFAULT_TOP_N):
    """Extract theme phrases from Wikipedia plot plaintext using tag-adjacent bigrams."""

    pseudo_cue_records = movie_keywords.plot_tags.build_pseudo_cue_records_from_plot_plaintext(
        plot_plaintext)
    tagging_paragraph_texts = \
        movie_keywords.plot_tags.build_tagging_paragraph_texts_from_pseudo_cue_records(
            pseudo_cue_records)

    if len(tagging_paragraph_texts) == 0:
        return []

    proper_noun_tokens = movie_keywords.plot_tags.collect_proper_noun_tokens_from_pseudo_cue_records(
        pseudo_cue_records)
    tag_score_by_text = _build_tag_score_by_text(pseudo_cue_records)
    phrase_score_pairs = _build_tag_adjacent_phrase_score_pairs(
        tagging_paragraph_texts,
        tag_score_by_text,
        proper_noun_tokens,
        pseudo_cue_records)
    deduped_theme_score_pairs = _drop_subsumed_phrases(phrase_score_pairs)

    return deduped_theme_score_pairs[:top_n]
