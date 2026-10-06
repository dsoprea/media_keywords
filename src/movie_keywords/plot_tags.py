"""KeyBERT theme tag extraction from Wikipedia plot plaintext."""

import functools
import re

import movie_keywords.config.plot_tags

_MID_SENTENCE_CAPITALIZED_TOKEN_PATTERN = re.compile(
    r"(?<=[a-z])\s+[A-Z][a-z]{2,}\b")
_CONTRACTION_FRAGMENT_TAG_PATTERN = re.compile(
    r"^[a-z]{2,5}(?:n|t|re|ve|ll|d)$")
_NON_ALPHANUMERIC_PLOT_TAG_TEXT_PATTERN = re.compile(
    r"[^a-z0-9]+")
_DESCRIPTIVE_UNIGRAM_PART_OF_SPEECH_TAGS = frozenset((
    "ADJ",
    "NOUN",
    "PROPN",
))
_PARAGRAPH_SPLIT_PATTERN = re.compile(
    r"\n\s*\n+")
_SENTENCE_SPLIT_PATTERN = re.compile(
    r"(?<=[.!?])\s+")


def distill_plot_tag_text(tag_text):
    """Return tag_text lower-cased with words separated by exactly one space."""

    lower_tag_text = tag_text.lower()
    alphanumeric_space_tag_text = _NON_ALPHANUMERIC_PLOT_TAG_TEXT_PATTERN.sub(
        " ",
        lower_tag_text)
    word_tokens = alphanumeric_space_tag_text.split()
    distilled_tag_text = " ".join(word_tokens)

    return distilled_tag_text


def build_distilled_plot_tag_texts_from_tag_score_pairs(tag_score_pairs):
    """Return distilled unique tag texts in score-pair order."""

    distilled_tag_texts = []
    seen_distilled_tag_texts = set()

    for tag_text, _tag_score in tag_score_pairs:
        distilled_tag_text = distill_plot_tag_text(tag_text)

        if distilled_tag_text == "":
            continue

        if distilled_tag_text in seen_distilled_tag_texts:
            continue

        seen_distilled_tag_texts.add(distilled_tag_text)
        distilled_tag_texts.append(distilled_tag_text)

    return distilled_tag_texts


def build_pseudo_cue_records_from_plot_plaintext(plot_plaintext):
    """Return paragraph or sentence pseudo-cue records from plot plaintext."""

    stripped_plot_plaintext = plot_plaintext.strip()

    if stripped_plot_plaintext == "":
        return []

    paragraph_texts = _PARAGRAPH_SPLIT_PATTERN.split(stripped_plot_plaintext)
    pseudo_cue_records = []

    for paragraph_text in paragraph_texts:
        normalized_paragraph_text = re.sub(r"\s+", " ", paragraph_text.strip())

        if normalized_paragraph_text == "":
            continue

        pseudo_cue_records.append({
            "text": normalized_paragraph_text,
        })

    if len(pseudo_cue_records) == 1 \
            and len(pseudo_cue_records[0]["text"]) \
            < movie_keywords.config.plot_tags.SHORT_PLOT_SENTENCE_SPLIT_THRESHOLD:
        sentence_texts = _SENTENCE_SPLIT_PATTERN.split(pseudo_cue_records[0]["text"])
        sentence_pseudo_cue_records = []

        for sentence_text in sentence_texts:
            normalized_sentence_text = sentence_text.strip()

            if normalized_sentence_text == "":
                continue

            sentence_pseudo_cue_records.append({
                "text": normalized_sentence_text,
            })

        if len(sentence_pseudo_cue_records) > 1:
            pseudo_cue_records = sentence_pseudo_cue_records

    return pseudo_cue_records


def build_tagging_paragraph_texts_from_pseudo_cue_records(pseudo_cue_records):
    """Return normalized per-paragraph strings used for tag candidate selection."""

    tagging_paragraph_texts = []

    for pseudo_cue_record in pseudo_cue_records:
        normalized_paragraph_text = pseudo_cue_record["text"].strip()

        if normalized_paragraph_text != "":
            tagging_paragraph_texts.append(normalized_paragraph_text)

    return tagging_paragraph_texts


def build_document_chunks_from_pseudo_cue_records(pseudo_cue_records, paragraphs_per_chunk):
    """Return plot chunks sized for KeyBERT embedding limits."""

    document_chunks = []
    paragraph_text_lines = []

    for pseudo_cue_record in pseudo_cue_records:
        normalized_paragraph_text = pseudo_cue_record["text"].strip()

        if normalized_paragraph_text == "":
            continue

        paragraph_text_lines.append(normalized_paragraph_text)

        if len(paragraph_text_lines) >= paragraphs_per_chunk:
            document_chunks.append("\n".join(paragraph_text_lines))
            paragraph_text_lines = []

    if len(paragraph_text_lines) > 0:
        document_chunks.append("\n".join(paragraph_text_lines))

    return document_chunks


def collect_proper_noun_tokens_from_pseudo_cue_records(pseudo_cue_records):
    """Return lowercase tokens that look like names from plot text."""

    proper_noun_tokens = set()

    for pseudo_cue_record in pseudo_cue_records:
        raw_paragraph_text = pseudo_cue_record["text"]

        for proper_noun_match in \
                _MID_SENTENCE_CAPITALIZED_TOKEN_PATTERN.finditer(raw_paragraph_text):
            capitalized_token = proper_noun_match.group().strip()
            lowercase_token = capitalized_token.lower()
            lowercase_token_pattern = re.compile(
                r"\b{token}\b".format(token=re.escape(lowercase_token)))

            if lowercase_token_pattern.search(raw_paragraph_text) is not None:
                continue

            proper_noun_tokens.add(lowercase_token)

    return proper_noun_tokens


def build_candidate_terms_from_tagging_paragraph_texts(tagging_paragraph_texts):
    """Return recurring unigram candidates using per-paragraph document frequency."""

    if len(tagging_paragraph_texts) == 0:
        return []

    try:
        import sklearn.feature_extraction.text
    except ImportError as error:
        raise ImportError(
            "scikit-learn is required for plot tags; install keybert") from error

    paragraph_count = len(tagging_paragraph_texts)
    min_document_frequency = movie_keywords.config.plot_tags.MIN_PARAGRAPH_DOCUMENT_FREQUENCY
    max_document_frequency = movie_keywords.config.plot_tags.MAX_PARAGRAPH_DOCUMENT_FREQUENCY

    if paragraph_count < min_document_frequency:
        min_document_frequency = 1

    if paragraph_count < 10:
        min_document_frequency = min(min_document_frequency, 2)

    max_document_count = int(max_document_frequency * paragraph_count)

    if max_document_count < min_document_frequency:
        max_document_frequency = 1.0

    count_vectorizer = sklearn.feature_extraction.text.CountVectorizer(
        ngram_range=(1, 1),
        stop_words="english",
        min_df=min_document_frequency,
        max_df=max_document_frequency,
        token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z]+\b")
    count_vectorizer.fit(tagging_paragraph_texts)
    candidate_terms = list(count_vectorizer.get_feature_names_out())

    return candidate_terms


def _rank_candidate_terms_by_paragraph_frequency(candidate_terms, tagging_paragraph_texts):
    """Return the most frequent candidate terms across paragraphs for KeyBERT."""

    paragraph_frequency_by_term = {}

    for candidate_term in candidate_terms:
        term_pattern = re.compile(
            r"\b{term}\b".format(term=re.escape(candidate_term)),
            flags=re.IGNORECASE)
        paragraph_frequency = 0

        for tagging_paragraph_text in tagging_paragraph_texts:
            if term_pattern.search(tagging_paragraph_text) is not None:
                paragraph_frequency = paragraph_frequency + 1

        paragraph_frequency_by_term[candidate_term] = paragraph_frequency

    ranked_candidate_terms = sorted(
        candidate_terms,
        key=lambda candidate_term: paragraph_frequency_by_term[candidate_term],
        reverse=True)

    return ranked_candidate_terms[
        :movie_keywords.config.plot_tags.MAX_KEYBERT_CANDIDATE_TERMS]


def build_tag_score_pairs_by_paragraph_frequency(
        candidate_tag_texts,
        tagging_paragraph_texts):
    """Return candidate tag texts ranked by paragraph document frequency."""

    paragraph_frequency_by_tag_text = {}

    for candidate_tag_text in candidate_tag_texts:
        tag_text_pattern = re.compile(
            r"\b{tag_text}\b".format(tag_text=re.escape(candidate_tag_text)),
            flags=re.IGNORECASE)
        paragraph_frequency = 0

        for tagging_paragraph_text in tagging_paragraph_texts:
            if tag_text_pattern.search(tagging_paragraph_text) is not None:
                paragraph_frequency = paragraph_frequency + 1

        paragraph_frequency_by_tag_text[candidate_tag_text] = paragraph_frequency

    tag_score_pairs = []

    for candidate_tag_text in candidate_tag_texts:
        paragraph_frequency = paragraph_frequency_by_tag_text[candidate_tag_text]

        if paragraph_frequency < 1:
            continue

        tag_score_pairs.append(
            (candidate_tag_text, float(paragraph_frequency)))

    tag_score_pairs.sort(
        key=lambda tag_score_pair: tag_score_pair[1],
        reverse=True)

    return tag_score_pairs


@functools.cache
def load_spacy_english_model():
    """Return the spaCy English model for plot tag and theme parsing."""

    try:
        import spacy
    except ImportError as error:
        raise ImportError(
            "spacy is required for plot tag part-of-speech filtering") from error

    try:
        return spacy.load("en_core_web_sm")
    except OSError as error:
        message = (
            "en_core_web_sm is not installed; run: python -m spacy download en_core_web_sm")
        raise OSError(message) from error


def build_part_of_speech_tags_by_lower_text_from_tagging_paragraph_texts(
        tagging_paragraph_texts,
        spacy_english_model):
    """Return each plot token's spaCy POS tags keyed by lowercase surface form."""

    part_of_speech_tags_by_lower_text = {}

    for tagging_paragraph_text in tagging_paragraph_texts:
        spacy_document = spacy_english_model(tagging_paragraph_text)

        for spacy_token in spacy_document:
            if spacy_token.is_punct or spacy_token.is_space:
                continue

            lower_text = spacy_token.text.lower()
            part_of_speech_tags_for_lower_text = \
                part_of_speech_tags_by_lower_text.get(lower_text)

            if part_of_speech_tags_for_lower_text is None:
                part_of_speech_tags_for_lower_text = set()
                part_of_speech_tags_by_lower_text[lower_text] = \
                    part_of_speech_tags_for_lower_text

            part_of_speech_tags_for_lower_text.add(spacy_token.pos_)

    return part_of_speech_tags_by_lower_text


def is_descriptive_unigram_tag_in_plot(
        tag_text,
        part_of_speech_tags_by_lower_text):
    """Return True when tag_text is used as a noun or adjective in the plot."""

    normalized_tag_text = tag_text.strip().lower()
    part_of_speech_tags_for_lower_text = \
        part_of_speech_tags_by_lower_text.get(normalized_tag_text)

    if part_of_speech_tags_for_lower_text is None:
        return False

    for part_of_speech_tag in part_of_speech_tags_for_lower_text:
        if part_of_speech_tag in _DESCRIPTIVE_UNIGRAM_PART_OF_SPEECH_TAGS:
            return True

    return False


def _is_general_theme_tag(
        tag_text,
        proper_noun_tokens,
        part_of_speech_tags_by_lower_text):
    """Return True when tag_text looks like a general descriptive theme tag."""

    normalized_tag_text = tag_text.strip().lower()

    if normalized_tag_text == "":
        return False

    if " " in normalized_tag_text:
        return False

    if len(normalized_tag_text) < 3:
        return False

    if not normalized_tag_text.isalpha():
        return False

    if normalized_tag_text in proper_noun_tokens:
        return False

    if normalized_tag_text in movie_keywords.config.plot_tags.THEME_TAG_STOP_WORDS:
        return False

    if normalized_tag_text in movie_keywords.config.plot_tags.PROFANITY_THEME_TAG_STOP_WORDS:
        return False

    if _CONTRACTION_FRAGMENT_TAG_PATTERN.match(normalized_tag_text) is not None:
        return False

    if not is_descriptive_unigram_tag_in_plot(
            normalized_tag_text,
            part_of_speech_tags_by_lower_text):
        return False

    return True


def merge_keyphrase_score_pairs_by_chunk_frequency(
        tag_score_pairs_by_chunk,
        top_n,
        min_chunk_occurrences):
    """Merge chunk keyphrase lists, preferring terms that recur across chunks."""

    chunk_occurrence_count_by_tag = {}
    score_sum_by_tag = {}

    for chunk_tag_score_pairs in tag_score_pairs_by_chunk:
        seen_tags_in_chunk = set()

        for tag_text, tag_score in chunk_tag_score_pairs:
            normalized_tag_text = tag_text.strip().lower()

            if normalized_tag_text in seen_tags_in_chunk:
                continue

            seen_tags_in_chunk.add(normalized_tag_text)

            if normalized_tag_text not in chunk_occurrence_count_by_tag:
                chunk_occurrence_count_by_tag[normalized_tag_text] = 0
                score_sum_by_tag[normalized_tag_text] = 0.0

            chunk_occurrence_count_by_tag[normalized_tag_text] = \
                chunk_occurrence_count_by_tag[normalized_tag_text] + 1
            score_sum_by_tag[normalized_tag_text] = \
                score_sum_by_tag[normalized_tag_text] + float(tag_score)

    ranked_tag_score_pairs = []

    for normalized_tag_text in chunk_occurrence_count_by_tag.keys():
        chunk_occurrence_count = chunk_occurrence_count_by_tag[normalized_tag_text]

        if chunk_occurrence_count < min_chunk_occurrences:
            continue

        average_score = \
            score_sum_by_tag[normalized_tag_text] / float(chunk_occurrence_count)
        ranked_score = average_score * float(chunk_occurrence_count)
        ranked_tag_score_pairs.append(
            (normalized_tag_text, ranked_score))

    ranked_tag_score_pairs.sort(
        key=lambda tag_score_pair: tag_score_pair[1],
        reverse=True)

    return ranked_tag_score_pairs[:top_n]


@functools.cache
def load_keybert_model():
    """Return a KeyBERT model, raising a clear error when keybert is missing."""

    try:
        import keybert
    except ImportError as error:
        raise ImportError(
            "keybert is required for plot tags") from error

    return keybert.KeyBERT()


def clear_keybert_model_cache_for_tests():
    """Clear the process-local KeyBERT model cache (for tests)."""

    load_keybert_model.cache_clear()


def extract_tags_from_plot_plaintext(
        plot_plaintext,
        top_n=movie_keywords.config.plot_tags.DEFAULT_TOP_N,
        paragraphs_per_chunk=movie_keywords.config.plot_tags.DEFAULT_PARAGRAPHS_PER_CHUNK):
    """Extract open theme tags from Wikipedia plot plaintext using KeyBERT."""

    pseudo_cue_records = build_pseudo_cue_records_from_plot_plaintext(plot_plaintext)
    tagging_paragraph_texts = build_tagging_paragraph_texts_from_pseudo_cue_records(
        pseudo_cue_records)
    document_chunks = build_document_chunks_from_pseudo_cue_records(
        pseudo_cue_records,
        paragraphs_per_chunk)

    if len(document_chunks) == 0:
        return []

    proper_noun_tokens = collect_proper_noun_tokens_from_pseudo_cue_records(
        pseudo_cue_records)
    spacy_english_model = load_spacy_english_model()
    part_of_speech_tags_by_lower_text = \
        build_part_of_speech_tags_by_lower_text_from_tagging_paragraph_texts(
            tagging_paragraph_texts,
            spacy_english_model)
    candidate_terms = build_candidate_terms_from_tagging_paragraph_texts(
        tagging_paragraph_texts)
    filtered_candidate_terms = []

    for candidate_term in candidate_terms:
        if _is_general_theme_tag(
                candidate_term,
                proper_noun_tokens,
                part_of_speech_tags_by_lower_text):
            filtered_candidate_terms.append(candidate_term)

    if len(filtered_candidate_terms) == 0:
        return []

    ranked_candidate_terms = _rank_candidate_terms_by_paragraph_frequency(
        filtered_candidate_terms,
        tagging_paragraph_texts)

    keyword_model = load_keybert_model()
    tag_score_pairs_by_chunk = []
    internal_top_n = top_n * movie_keywords.config.plot_tags.INTERNAL_CANDIDATE_MULTIPLIER

    for document_chunk in document_chunks:
        chunk_tag_score_pairs = keyword_model.extract_keywords(
            document_chunk,
            candidates=ranked_candidate_terms,
            keyphrase_ngram_range=(1, 1),
            stop_words="english",
            use_mmr=True,
            diversity=movie_keywords.config.plot_tags.KEYBERT_DIVERSITY,
            top_n=internal_top_n)
        tag_score_pairs_by_chunk.append(chunk_tag_score_pairs)

    min_chunk_occurrences = movie_keywords.config.plot_tags.MIN_CHUNK_TAG_OCCURRENCES

    if len(document_chunks) < min_chunk_occurrences:
        min_chunk_occurrences = 1

    merged_tag_score_pairs = merge_keyphrase_score_pairs_by_chunk_frequency(
        tag_score_pairs_by_chunk,
        top_n * movie_keywords.config.plot_tags.INTERNAL_CANDIDATE_MULTIPLIER,
        min_chunk_occurrences)

    general_tag_score_pairs = []

    for tag_text, tag_score in merged_tag_score_pairs:
        if _is_general_theme_tag(
                tag_text,
                proper_noun_tokens,
                part_of_speech_tags_by_lower_text):
            general_tag_score_pairs.append((tag_text, tag_score))

    return general_tag_score_pairs[:top_n]
