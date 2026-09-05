"""Theme phrase extraction from Wikipedia plot plaintext."""

import functools
import re

import movie_keywords.config.plot_tags
import movie_keywords.config.plot_themes
import movie_keywords.config.reference_vocabulary_tags
import movie_keywords.plot_tags

_CONTRACTION_FRAGMENT_TAG_PATTERN = re.compile(
    r"^[a-z]{2,5}(?:n|t|re|ve|ll|d)$")
_DIGIT_TOKEN_PATTERN = re.compile(
    r"\d")


def _phrase_looks_like_title_case_name(phrase_text, pseudo_cue_records):
    """Return True when phrase_text appears title-cased as a name in plot text."""

    phrase_tokens = phrase_text.strip().lower().split()
    keyphrase_ngram_range = movie_keywords.config.plot_themes.KEYPHRASE_NGRAM_RANGE

    if len(phrase_tokens) < keyphrase_ngram_range[0]:
        return False

    title_case_token_parts = []

    for phrase_token in phrase_tokens:
        title_case_token_parts.append(re.escape(phrase_token.capitalize()))

    title_case_phrase_pattern = re.compile(
        r"\b{title_case_phrase}\b".format(
            title_case_phrase=" ".join(title_case_token_parts)))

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
    """Return True when phrase_text looks like a general theme phrase."""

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

    if len(phrase_tokens) == 2 \
            and phrase_tokens[0] == phrase_tokens[1]:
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


def filter_theme_phrase_score_pairs_by_threshold(phrase_score_pairs, score_threshold):
    """Return phrase score pairs whose score is at or above score_threshold."""

    threshold_filtered_phrase_score_pairs = []

    for phrase_text, phrase_score in phrase_score_pairs:
        if phrase_score >= score_threshold:
            threshold_filtered_phrase_score_pairs.append((phrase_text, phrase_score))

    return threshold_filtered_phrase_score_pairs


def finalize_theme_phrase_score_pairs(
        phrase_score_pairs,
        score_threshold,
        proper_noun_tokens,
        pseudo_cue_records,
        tags_source):
    """Apply score threshold, validation, and subsumption deduplication."""

    threshold_filtered_phrase_score_pairs = \
        filter_theme_phrase_score_pairs_by_threshold(
            phrase_score_pairs,
            score_threshold)

    if tags_source == "ngrams":

        validated_phrase_score_pairs = []

        for phrase_text, phrase_score in threshold_filtered_phrase_score_pairs:
            if _is_valid_theme_phrase(
                    phrase_text,
                    proper_noun_tokens,
                    pseudo_cue_records):
                validated_phrase_score_pairs.append((phrase_text, phrase_score))
    else:
        validated_phrase_score_pairs = threshold_filtered_phrase_score_pairs

    deduped_phrase_score_pairs = _drop_subsumed_phrases(validated_phrase_score_pairs)
    deduped_phrase_score_pairs.sort(
        key=lambda phrase_score_pair: phrase_score_pair[1],
        reverse=True)

    return deduped_phrase_score_pairs


def resolve_tags_source_for_theme_tagging(tags_source):
    """Return the embedded vocabulary source used for themes given a --tags value."""

    if tags_source in movie_keywords.config.plot_themes.TAGS_SOURCE_FOR_THEME_TAGGING_BY_TAGS_SOURCE:
        return movie_keywords.config.plot_themes.TAGS_SOURCE_FOR_THEME_TAGGING_BY_TAGS_SOURCE[
            tags_source]

    return tags_source


def resolve_effective_theme_tags_source(tags_source, theme_tags_source=None):
    """Return the tag source used for theme extraction."""

    if theme_tags_source is None:
        theme_tags_source = movie_keywords.config.plot_themes.DEFAULT_THEME_TAGS_SOURCE

    return theme_tags_source


def _spacy_pos_tag_unigram_is_valid(candidate_text, proper_noun_tokens):
    """Return True when a spaCy noun/adjective token is a valid plot tag unigram."""

    if len(candidate_text) < 3:
        return False

    if not candidate_text.isalpha():
        return False

    if candidate_text in proper_noun_tokens:
        return False

    if candidate_text in movie_keywords.config.plot_tags.THEME_TAG_STOP_WORDS:
        return False

    if candidate_text in movie_keywords.config.plot_tags.PROFANITY_THEME_TAG_STOP_WORDS:
        return False

    if _CONTRACTION_FRAGMENT_TAG_PATTERN.match(candidate_text) is not None:
        return False

    return True


def extract_pos_tagging_and_noun_phrases_spacy_tag_score_pairs_from_plot_plaintext(
        plot_plaintext,
        top_n=movie_keywords.config.plot_tags.DEFAULT_TOP_N):
    """Extract plot tags from spaCy part-of-speech tokens and noun phrases."""

    pseudo_cue_records = movie_keywords.plot_tags.build_pseudo_cue_records_from_plot_plaintext(
        plot_plaintext)
    tagging_paragraph_texts = \
        movie_keywords.plot_tags.build_tagging_paragraph_texts_from_pseudo_cue_records(
            pseudo_cue_records)

    if len(tagging_paragraph_texts) == 0:
        return []

    proper_noun_tokens = movie_keywords.plot_tags.collect_proper_noun_tokens_from_pseudo_cue_records(
        pseudo_cue_records)
    spacy_english_model = movie_keywords.plot_tags.load_spacy_english_model()
    candidate_tag_texts = []
    seen_candidate_tag_texts = set()

    for pseudo_cue_record in pseudo_cue_records:
        spacy_document = spacy_english_model(pseudo_cue_record["text"])

        for spacy_token in spacy_document:
            if spacy_token.is_punct or spacy_token.is_space:
                continue

            if spacy_token.pos_ not in ("ADJ", "NOUN", "PROPN"):
                continue

            candidate_tag_text = spacy_token.text.lower()

            if candidate_tag_text in seen_candidate_tag_texts:
                continue

            if not _spacy_pos_tag_unigram_is_valid(
                    candidate_tag_text,
                    proper_noun_tokens):
                continue

            seen_candidate_tag_texts.add(candidate_tag_text)
            candidate_tag_texts.append(candidate_tag_text)

        for noun_chunk in spacy_document.noun_chunks:
            normalized_phrase_text = re.sub(
                r"\s+",
                " ",
                noun_chunk.text.strip().lower())

            if normalized_phrase_text in seen_candidate_tag_texts:
                continue

            if not _is_valid_theme_phrase(
                    normalized_phrase_text,
                    proper_noun_tokens,
                    pseudo_cue_records):
                continue

            seen_candidate_tag_texts.add(normalized_phrase_text)
            candidate_tag_texts.append(normalized_phrase_text)

    tag_score_pairs = movie_keywords.plot_tags.build_tag_score_pairs_by_paragraph_frequency(
        candidate_tag_texts,
        tagging_paragraph_texts)

    return tag_score_pairs[:top_n]


def extract_vocabulary_tag_score_pairs_from_plot_plaintext(
        plot_plaintext,
        tags_source,
        score_threshold,
        top_n):
    """Score embedded vocabulary tags against plot text and return the top matches."""

    if tags_source not in movie_keywords.config.plot_themes.TAGS_SOURCE_CHOICES:
        message = (
            "unsupported tags_source={tags_source}; "
            "expected one of {choices}".format(
                tags_source=tags_source,
                choices=", ".join(movie_keywords.config.plot_themes.TAGS_SOURCE_CHOICES)))
        raise ValueError(message)

    if tags_source == "ngrams":
        message = (
            "extract_vocabulary_tag_score_pairs_from_plot_plaintext does not support "
            "tags_source=ngrams")
        raise ValueError(message)

    if tags_source == \
            movie_keywords.config.plot_themes.POS_TAGGING_AND_NOUN_PHRASES_SPACY_TAGS_SOURCE:
        message = (
            "extract_vocabulary_tag_score_pairs_from_plot_plaintext does not support "
            "tags_source=pos_tagging_and_noun_phrases_spacy")
        raise ValueError(message)

    pseudo_cue_records = movie_keywords.plot_tags.build_pseudo_cue_records_from_plot_plaintext(
        plot_plaintext)
    document_chunks = movie_keywords.plot_tags.build_document_chunks_from_pseudo_cue_records(
        pseudo_cue_records,
        movie_keywords.config.plot_tags.DEFAULT_PARAGRAPHS_PER_CHUNK)

    if len(document_chunks) == 0:
        return []

    proper_noun_tokens = movie_keywords.plot_tags.collect_proper_noun_tokens_from_pseudo_cue_records(
        pseudo_cue_records)
    phrase_score_pairs = _extract_theme_phrase_score_pairs_embedded_vocabulary(
        document_chunks,
        tags_source)
    finalized_phrase_score_pairs = finalize_theme_phrase_score_pairs(
        phrase_score_pairs,
        score_threshold,
        proper_noun_tokens,
        pseudo_cue_records,
        tags_source)

    return finalized_phrase_score_pairs[:top_n]


def build_embedded_vocabulary_theme_candidate_phrases(tags_source):
    """Return the embedded tag vocabulary for tags_source."""

    if tags_source not in \
            movie_keywords.config.reference_vocabulary_tags.EMBEDDED_VOCABULARY_TAGS_BY_SOURCE:
        message = (
            "unsupported embedded vocabulary tags_source={tags_source}; "
            "expected one of {choices}".format(
                tags_source=tags_source,
                choices=", ".join(
                    movie_keywords.config.reference_vocabulary_tags.EMBEDDED_VOCABULARY_TAGS_SOURCE_CHOICES)))
        raise ValueError(message)

    embedded_vocabulary_tags = \
        movie_keywords.config.reference_vocabulary_tags.EMBEDDED_VOCABULARY_TAGS_BY_SOURCE[
            tags_source]

    return list(embedded_vocabulary_tags)


def build_movielens_theme_candidate_phrases():
    """Return the embedded MovieLens Tag Genome vocabulary."""

    return build_embedded_vocabulary_theme_candidate_phrases("movielens")


def build_theme_candidate_phrases_from_tagging_paragraph_texts(tagging_paragraph_texts):
    """Return recurring multi-word phrase candidates using per-paragraph document frequency."""

    if len(tagging_paragraph_texts) == 0:
        return []

    try:
        import sklearn.feature_extraction.text
    except ImportError as error:
        raise ImportError(
            "scikit-learn is required for plot themes; install keybert") from error

    paragraph_count = len(tagging_paragraph_texts)
    min_document_frequency = movie_keywords.config.plot_tags.MIN_PARAGRAPH_DOCUMENT_FREQUENCY
    max_document_frequency = movie_keywords.config.plot_tags.MAX_PARAGRAPH_DOCUMENT_FREQUENCY
    keyphrase_ngram_range = movie_keywords.config.plot_themes.KEYPHRASE_NGRAM_RANGE

    if paragraph_count < min_document_frequency:
        min_document_frequency = 1

    max_document_count = int(max_document_frequency * paragraph_count)

    if max_document_count < min_document_frequency:
        max_document_frequency = 1.0

    min_document_frequency_attempts = [min_document_frequency]
    if min_document_frequency > 1:
        min_document_frequency_attempts.append(1)

    for attempt_min_document_frequency in min_document_frequency_attempts:
        if attempt_min_document_frequency > paragraph_count:
            continue

        count_vectorizer = sklearn.feature_extraction.text.CountVectorizer(
            ngram_range=keyphrase_ngram_range,
            stop_words="english",
            min_df=attempt_min_document_frequency,
            max_df=max_document_frequency,
            token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z]+\b")

        try:
            count_vectorizer.fit(tagging_paragraph_texts)
        except ValueError:
            continue

        candidate_phrases = list(count_vectorizer.get_feature_names_out())

        return candidate_phrases

    return []


def _rank_theme_candidate_phrases_by_paragraph_frequency(
        candidate_phrases,
        tagging_paragraph_texts):
    """Return theme candidate phrases ranked by paragraph document frequency."""

    paragraph_frequency_by_phrase = {}

    for candidate_phrase in candidate_phrases:
        phrase_pattern = re.compile(
            r"\b{phrase}\b".format(phrase=re.escape(candidate_phrase)),
            flags=re.IGNORECASE)
        paragraph_frequency = 0

        for tagging_paragraph_text in tagging_paragraph_texts:
            if phrase_pattern.search(tagging_paragraph_text) is not None:
                paragraph_frequency = paragraph_frequency + 1

        paragraph_frequency_by_phrase[candidate_phrase] = paragraph_frequency

    ranked_candidate_phrases = sorted(
        candidate_phrases,
        key=lambda candidate_phrase: paragraph_frequency_by_phrase[candidate_phrase],
        reverse=True)

    return ranked_candidate_phrases[
        :movie_keywords.config.plot_tags.MAX_KEYBERT_CANDIDATE_TERMS]


def _score_theme_candidate_phrases_with_keybert(
        document_chunks,
        ranked_candidate_phrases,
        keyphrase_ngram_range):
    """Score theme candidate phrases with KeyBERT across plot document chunks."""

    if len(ranked_candidate_phrases) == 0:
        return []

    keyword_model = movie_keywords.plot_tags.load_keybert_model()
    internal_extraction_cap = movie_keywords.config.plot_themes.INTERNAL_EXTRACTION_CAP
    keyphrase_score_pairs_by_chunk = []
    internal_top_n = internal_extraction_cap

    if len(ranked_candidate_phrases) < internal_top_n:
        internal_top_n = len(ranked_candidate_phrases)

    for document_chunk in document_chunks:
        chunk_keyphrase_score_pairs = keyword_model.extract_keywords(
            document_chunk,
            candidates=ranked_candidate_phrases,
            keyphrase_ngram_range=keyphrase_ngram_range,
            stop_words="english",
            use_mmr=True,
            diversity=movie_keywords.config.plot_tags.KEYBERT_DIVERSITY,
            top_n=internal_top_n)
        keyphrase_score_pairs_by_chunk.append(chunk_keyphrase_score_pairs)

    min_chunk_occurrences = movie_keywords.config.plot_tags.MIN_CHUNK_TAG_OCCURRENCES

    if len(document_chunks) < min_chunk_occurrences:
        min_chunk_occurrences = 1

    merged_phrase_score_pairs = movie_keywords.plot_tags.merge_keyphrase_score_pairs_by_chunk_frequency(
        keyphrase_score_pairs_by_chunk,
        internal_extraction_cap,
        min_chunk_occurrences)

    return merged_phrase_score_pairs


@functools.cache
def _load_embedded_vocabulary_tag_embeddings(tags_source):
    """Return embedded vocabulary tag texts and their sentence-transformer embeddings."""

    embedded_vocabulary_candidate_phrases = \
        build_embedded_vocabulary_theme_candidate_phrases(tags_source)
    keyword_model = movie_keywords.plot_tags.load_keybert_model()
    tag_embeddings = keyword_model.model.embed(embedded_vocabulary_candidate_phrases)

    return embedded_vocabulary_candidate_phrases, tag_embeddings


def _score_embedded_vocabulary_candidate_phrases_by_embedding_similarity(
        document_chunks,
        tags_source):
    """Score every embedded vocabulary tag by cosine similarity to plot chunk embeddings."""

    if len(document_chunks) == 0:
        return []

    try:
        import sklearn.metrics.pairwise
    except ImportError as error:
        raise ImportError(
            "scikit-learn is required for embedded vocabulary theme matching; install keybert") from error

    embedded_vocabulary_candidate_phrases, tag_embeddings = \
        _load_embedded_vocabulary_tag_embeddings(tags_source)
    keyword_model = movie_keywords.plot_tags.load_keybert_model()
    chunk_embeddings = keyword_model.model.embed(document_chunks)
    similarity_matrix = sklearn.metrics.pairwise.cosine_similarity(
        chunk_embeddings,
        tag_embeddings)
    phrase_score_pairs = []

    for tag_index, phrase_text in enumerate(embedded_vocabulary_candidate_phrases):
        max_phrase_score = 0.0

        for chunk_index in range(len(document_chunks)):
            chunk_phrase_score = float(similarity_matrix[chunk_index, tag_index])

            if chunk_phrase_score > max_phrase_score:
                max_phrase_score = chunk_phrase_score

        phrase_score_pairs.append((phrase_text, max_phrase_score))

    phrase_score_pairs.sort(
        key=lambda phrase_score_pair: phrase_score_pair[1],
        reverse=True)

    return phrase_score_pairs


@functools.cache
def _load_movielens_tag_embeddings():
    """Return MovieLens tag texts and their sentence-transformer embeddings."""

    return _load_embedded_vocabulary_tag_embeddings("movielens")


def _score_movielens_candidate_phrases_by_embedding_similarity(document_chunks):
    """Score every MovieLens tag by cosine similarity to plot chunk embeddings."""

    return _score_embedded_vocabulary_candidate_phrases_by_embedding_similarity(
        document_chunks,
        "movielens")


def collect_noun_chunk_phrases_from_pseudo_cue_records(
        pseudo_cue_records,
        proper_noun_tokens):
    """Return validated noun-chunk phrases from spaCy dependency parses."""

    spacy_english_model = movie_keywords.plot_tags.load_spacy_english_model()
    noun_chunk_phrases = []
    seen_phrase_texts = set()

    for pseudo_cue_record in pseudo_cue_records:
        spacy_document = spacy_english_model(pseudo_cue_record["text"])

        for noun_chunk in spacy_document.noun_chunks:
            normalized_phrase_text = re.sub(
                r"\s+",
                " ",
                noun_chunk.text.strip().lower())

            if normalized_phrase_text in seen_phrase_texts:
                continue

            if not _is_valid_theme_phrase(
                    normalized_phrase_text,
                    proper_noun_tokens,
                    pseudo_cue_records):
                continue

            seen_phrase_texts.add(normalized_phrase_text)
            noun_chunk_phrases.append(normalized_phrase_text)

    return noun_chunk_phrases


def _extract_theme_phrase_score_pairs_embedded_vocabulary(document_chunks, tags_source):
    """Score embedded vocabulary tags against plot chunks by embedding similarity."""

    phrase_score_pairs = \
        _score_embedded_vocabulary_candidate_phrases_by_embedding_similarity(
            document_chunks,
            tags_source)
    internal_extraction_cap = movie_keywords.config.plot_themes.INTERNAL_EXTRACTION_CAP

    return phrase_score_pairs[:internal_extraction_cap]


def _extract_theme_phrase_score_pairs_movielens(document_chunks):
    """Score embedded MovieLens tags against plot chunks by embedding similarity."""

    return _extract_theme_phrase_score_pairs_embedded_vocabulary(
        document_chunks,
        "movielens")


def _extract_theme_phrase_score_pairs_keybert(
        pseudo_cue_records,
        tagging_paragraph_texts,
        document_chunks,
        proper_noun_tokens):
    """Extract theme phrase scores using CountVectorizer candidates and KeyBERT."""

    candidate_phrases = \
        build_theme_candidate_phrases_from_tagging_paragraph_texts(
            tagging_paragraph_texts)
    filtered_candidate_phrases = []

    for candidate_phrase in candidate_phrases:
        if _is_valid_theme_phrase(
                candidate_phrase,
                proper_noun_tokens,
                pseudo_cue_records):
            filtered_candidate_phrases.append(candidate_phrase)

    if len(filtered_candidate_phrases) == 0:
        return []

    ranked_candidate_phrases = \
        _rank_theme_candidate_phrases_by_paragraph_frequency(
            filtered_candidate_phrases,
            tagging_paragraph_texts)

    return _score_theme_candidate_phrases_with_keybert(
        document_chunks,
        ranked_candidate_phrases,
        movie_keywords.config.plot_themes.KEYPHRASE_NGRAM_RANGE)


def _extract_theme_phrase_score_pairs_dependent(
        pseudo_cue_records,
        document_chunks,
        proper_noun_tokens):
    """Extract theme phrase scores from spaCy noun chunks scored with KeyBERT."""

    noun_chunk_phrases = collect_noun_chunk_phrases_from_pseudo_cue_records(
        pseudo_cue_records,
        proper_noun_tokens)

    if len(noun_chunk_phrases) == 0:
        return []

    return _score_theme_candidate_phrases_with_keybert(
        document_chunks,
        noun_chunk_phrases,
        movie_keywords.config.plot_themes.KEYPHRASE_NGRAM_RANGE)


def extract_themes_from_plot_plaintext(
        plot_plaintext,
        theme_method,
        score_threshold,
        tags_source=movie_keywords.config.plot_themes.DEFAULT_TAGS_SOURCE,
        theme_tags_source=movie_keywords.config.plot_themes.DEFAULT_THEME_TAGS_SOURCE):
    """Extract theme phrases from Wikipedia plot plaintext."""

    if theme_method not in movie_keywords.config.plot_themes.THEME_METHOD_CHOICES:
        message = (
            "unsupported theme_method={theme_method}; "
            "expected one of {choices}".format(
                theme_method=theme_method,
                choices=", ".join(movie_keywords.config.plot_themes.THEME_METHOD_CHOICES)))
        raise ValueError(message)

    if tags_source not in movie_keywords.config.plot_themes.TAGS_SOURCE_CHOICES:
        message = (
            "unsupported tags_source={tags_source}; "
            "expected one of {choices}".format(
                tags_source=tags_source,
                choices=", ".join(movie_keywords.config.plot_themes.TAGS_SOURCE_CHOICES)))
        raise ValueError(message)

    if theme_tags_source not in movie_keywords.config.plot_themes.TAGS_SOURCE_CHOICES:
        message = (
            "unsupported theme_tags_source={theme_tags_source}; "
            "expected one of {choices}".format(
                theme_tags_source=theme_tags_source,
                choices=", ".join(movie_keywords.config.plot_themes.TAGS_SOURCE_CHOICES)))
        raise ValueError(message)

    pseudo_cue_records = movie_keywords.plot_tags.build_pseudo_cue_records_from_plot_plaintext(
        plot_plaintext)
    tagging_paragraph_texts = \
        movie_keywords.plot_tags.build_tagging_paragraph_texts_from_pseudo_cue_records(
            pseudo_cue_records)
    document_chunks = movie_keywords.plot_tags.build_document_chunks_from_pseudo_cue_records(
        pseudo_cue_records,
        movie_keywords.config.plot_tags.DEFAULT_PARAGRAPHS_PER_CHUNK)

    if len(document_chunks) == 0:
        return []

    proper_noun_tokens = movie_keywords.plot_tags.collect_proper_noun_tokens_from_pseudo_cue_records(
        pseudo_cue_records)
    effective_theme_tags_source = resolve_effective_theme_tags_source(
        tags_source,
        theme_tags_source)

    if effective_theme_tags_source == "ngrams":
        if theme_method == "keybert":
            phrase_score_pairs = _extract_theme_phrase_score_pairs_keybert(
                pseudo_cue_records,
                tagging_paragraph_texts,
                document_chunks,
                proper_noun_tokens)
        else:
            phrase_score_pairs = _extract_theme_phrase_score_pairs_dependent(
                pseudo_cue_records,
                document_chunks,
                proper_noun_tokens)
    elif effective_theme_tags_source == \
            movie_keywords.config.plot_themes.POS_TAGGING_AND_NOUN_PHRASES_SPACY_TAGS_SOURCE:
        phrase_score_pairs = \
            extract_pos_tagging_and_noun_phrases_spacy_tag_score_pairs_from_plot_plaintext(
                plot_plaintext,
                top_n=movie_keywords.config.plot_themes.INTERNAL_EXTRACTION_CAP)
    else:
        phrase_score_pairs = _extract_theme_phrase_score_pairs_embedded_vocabulary(
            document_chunks,
            effective_theme_tags_source)

    finalize_tags_source = effective_theme_tags_source

    if effective_theme_tags_source == \
            movie_keywords.config.plot_themes.POS_TAGGING_AND_NOUN_PHRASES_SPACY_TAGS_SOURCE:
        finalize_tags_source = "ngrams"

    return finalize_theme_phrase_score_pairs(
        phrase_score_pairs,
        score_threshold,
        proper_noun_tokens,
        pseudo_cue_records,
        finalize_tags_source)
