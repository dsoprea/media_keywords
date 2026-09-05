"""KeyBERT topic keyphrase extraction from Wikipedia plot plaintext."""

import re

import movie_keywords.config.plot_tags
import movie_keywords.config.plot_topics
import movie_keywords.plot_tags

_SENTENCE_SPLIT_PATTERN = re.compile(
    r"(?<=[.!?])\s+")
_PLOT_PHRASE_TOKEN_PATTERN = re.compile(
    r"(?u)\b[a-zA-Z][a-zA-Z'-]*\b")
_NOUN_PHRASE_PART_OF_SPEECH_TAGS = frozenset((
    "ADJ",
    "NOUN",
    "PROPN",
))


def tokenize_plot_plaintext_for_phrase_matching(plot_plaintext):
    """Return lower-cased plot tokens in source order for phrase contiguity checks."""

    plot_tokens = []

    for plot_token in _PLOT_PHRASE_TOKEN_PATTERN.findall(plot_plaintext):
        lower_plot_token = plot_token.lower()
        hyphen_separated_token_texts = lower_plot_token.split("-")

        for hyphen_separated_token_text in hyphen_separated_token_texts:
            if hyphen_separated_token_text != "":
                plot_tokens.append(hyphen_separated_token_text)

    return plot_tokens


def phrase_tokens_are_contiguous_in_plot_tokens(phrase_text, plot_tokens):
    """Return True when phrase_text tokens appear consecutively in plot_tokens."""

    phrase_tokens = phrase_text.strip().lower().split()
    phrase_token_count = len(phrase_tokens)

    if phrase_token_count == 0 or phrase_token_count > len(plot_tokens):
        return False

    for plot_token_index in range(len(plot_tokens) - phrase_token_count + 1):
        if plot_tokens[plot_token_index:plot_token_index + phrase_token_count] == phrase_tokens:
            return True

    return False


def build_sentence_pseudo_cue_records_from_plot_plaintext(plot_plaintext):
    """Return one pseudo-cue record per plot sentence for topic candidate selection."""

    paragraph_pseudo_cue_records = \
        movie_keywords.plot_tags.build_pseudo_cue_records_from_plot_plaintext(plot_plaintext)
    sentence_pseudo_cue_records = []

    for paragraph_pseudo_cue_record in paragraph_pseudo_cue_records:
        paragraph_text = paragraph_pseudo_cue_record["text"].strip()

        if paragraph_text == "":
            continue

        sentence_texts = _SENTENCE_SPLIT_PATTERN.split(paragraph_text)

        for sentence_text in sentence_texts:
            normalized_sentence_text = sentence_text.strip()

            if normalized_sentence_text != "":
                sentence_pseudo_cue_records.append({
                    "text": normalized_sentence_text,
                })

    if len(sentence_pseudo_cue_records) == 0:
        return paragraph_pseudo_cue_records

    return sentence_pseudo_cue_records


def _normalize_noun_chunk_phrase_text(noun_chunk_text):
    """Return a lower-cased noun-chunk phrase without leading determiners or punctuation."""

    normalized_phrase_text = re.sub(
        r"\s+",
        " ",
        noun_chunk_text.strip().lower())
    normalized_phrase_text = re.sub(
        r"^[^\w]+",
        "",
        normalized_phrase_text)
    phrase_tokens = normalized_phrase_text.split()

    while len(phrase_tokens) > 0 \
            and phrase_tokens[0] in movie_keywords.config.plot_topics.NOUN_CHUNK_LEADING_DETERMINERS:
        phrase_tokens = phrase_tokens[1:]

    return " ".join(phrase_tokens)


def _build_topic_phrase_candidates_from_noun_chunk(noun_chunk):
    """Return 2–3 word phrases anchored on the noun-chunk head, not sliding windows."""

    chunk_spacy_tokens = [
        spacy_token for spacy_token in noun_chunk
        if not spacy_token.is_punct and not spacy_token.is_space]
    plot_summary_verb_lemmas = \
        movie_keywords.config.plot_topics.PLOT_SUMMARY_VERB_LEMMAS

    for spacy_token in chunk_spacy_tokens:
        if spacy_token.lemma_.lower() in plot_summary_verb_lemmas:
            return []

    content_token_texts = []

    for spacy_token in chunk_spacy_tokens:
        lower_text = spacy_token.text.lower()
        hyphen_separated_token_texts = lower_text.split("-")

        for hyphen_separated_token_text in hyphen_separated_token_texts:
            if hyphen_separated_token_text == "":
                continue

            if hyphen_separated_token_text in movie_keywords.config.plot_topics.NOUN_CHUNK_LEADING_DETERMINERS:
                continue

            content_token_texts.append(hyphen_separated_token_text)

    if len(content_token_texts) == 0:
        return []

    root_lower_text = noun_chunk.root.text.lower()

    if root_lower_text in content_token_texts:
        root_index = content_token_texts.index(root_lower_text)
    else:
        root_index = len(content_token_texts) - 1

    candidate_phrases = []
    keyphrase_ngram_range = movie_keywords.config.plot_topics.KEYPHRASE_NGRAM_RANGE
    minimum_token_count = keyphrase_ngram_range[0]
    maximum_token_count = keyphrase_ngram_range[1]

    for phrase_token_count in range(minimum_token_count, maximum_token_count + 1):
        start_index = root_index - phrase_token_count + 1

        if start_index < 0:
            continue

        phrase_tokens = content_token_texts[start_index:root_index + 1]

        if len(phrase_tokens) != phrase_token_count:
            continue

        candidate_phrases.append(" ".join(phrase_tokens))

    return candidate_phrases


def _phrase_has_plot_summary_verb_lemma(phrase_text, token_lemmas_by_lower_text):
    """Return True when phrase_text contains a plot-summary verb lemma."""

    for phrase_token in phrase_text.strip().lower().split():
        phrase_token_lemma = token_lemmas_by_lower_text.get(phrase_token)

        if phrase_token_lemma is None:
            continue

        if phrase_token_lemma in movie_keywords.config.plot_topics.PLOT_SUMMARY_VERB_LEMMAS:
            return True

    return False


def _phrase_has_descriptor_or_role_shape(phrase_text):
    """Return True when phrase_text looks like a character or setting descriptor."""

    phrase_tokens = phrase_text.strip().lower().split()

    if phrase_tokens[0] in movie_keywords.config.plot_topics.TOPIC_PHRASE_DESCRIPTOR_ADJECTIVES:
        return True

    if phrase_tokens[-1] in movie_keywords.config.plot_topics.TOPIC_PHRASE_ROLE_NOUNS:
        return True

    return False


def build_token_lemmas_by_lower_text_from_tagging_paragraph_texts(
        tagging_paragraph_texts,
        spacy_english_model):
    """Return the first spaCy lemma observed for each lower-cased plot token."""

    token_lemmas_by_lower_text = {}

    for tagging_paragraph_text in tagging_paragraph_texts:
        spacy_document = spacy_english_model(tagging_paragraph_text)

        for spacy_token in spacy_document:
            if spacy_token.is_punct or spacy_token.is_space:
                continue

            lower_text = spacy_token.text.lower()
            token_lemmas_by_lower_text.setdefault(
                lower_text,
                spacy_token.lemma_.lower())

    return token_lemmas_by_lower_text


def build_candidate_phrases_from_tagging_paragraph_texts(tagging_paragraph_texts):
    """Return recurring bigram and trigram candidates using per-paragraph document frequency."""

    if len(tagging_paragraph_texts) == 0:
        return []

    try:
        import sklearn.feature_extraction.text
    except ImportError as error:
        raise ImportError(
            "scikit-learn is required for plot topics; install keybert") from error

    paragraph_count = len(tagging_paragraph_texts)
    min_document_frequency = \
        movie_keywords.config.plot_topics.MIN_PARAGRAPH_DOCUMENT_FREQUENCY
    max_document_frequency = \
        movie_keywords.config.plot_topics.MAX_PARAGRAPH_DOCUMENT_FREQUENCY
    keyphrase_ngram_range = movie_keywords.config.plot_topics.KEYPHRASE_NGRAM_RANGE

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


def collect_topic_candidate_phrases_from_sentence_pseudo_cue_records(
        sentence_pseudo_cue_records,
        tagging_paragraph_texts,
        proper_noun_tokens,
        pseudo_cue_records,
        part_of_speech_tags_by_lower_text,
        plot_tokens,
        token_lemmas_by_lower_text):
    """Return noun-chunk topic candidates anchored on each chunk head."""

    candidate_phrases = []
    seen_candidate_phrases = set()
    spacy_english_model = movie_keywords.plot_tags.load_spacy_english_model()

    for sentence_pseudo_cue_record in sentence_pseudo_cue_records:
        spacy_document = spacy_english_model(sentence_pseudo_cue_record["text"])

        for noun_chunk in spacy_document.noun_chunks:
            for normalized_phrase_text in _build_topic_phrase_candidates_from_noun_chunk(
                    noun_chunk):

                if normalized_phrase_text in seen_candidate_phrases:
                    continue

                if not _is_topic_phrase(
                        normalized_phrase_text,
                        proper_noun_tokens,
                        pseudo_cue_records,
                        part_of_speech_tags_by_lower_text,
                        plot_tokens,
                        token_lemmas_by_lower_text):
                    continue

                seen_candidate_phrases.add(normalized_phrase_text)
                candidate_phrases.append(normalized_phrase_text)

    return candidate_phrases


def _rank_candidate_phrases_by_paragraph_frequency(
        candidate_phrases,
        tagging_paragraph_texts):
    """Return the most frequent candidate phrases across paragraphs for KeyBERT."""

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
        :movie_keywords.config.plot_topics.MAX_KEYBERT_CANDIDATE_PHRASES]


def _phrase_has_plot_verb_only_token(phrase_text, part_of_speech_tags_by_lower_text):
    """Return True when phrase_text contains a token used only as a verb in the plot."""

    for phrase_token in phrase_text.strip().lower().split():
        part_of_speech_tags_for_lower_text = \
            part_of_speech_tags_by_lower_text.get(phrase_token)

        if part_of_speech_tags_for_lower_text is None:
            continue

        if "VERB" in part_of_speech_tags_for_lower_text \
                and part_of_speech_tags_for_lower_text.isdisjoint({
                    "NOUN",
                    "PROPN",
                    "ADJ",
                }):
            return True

    return False


def _phrase_has_noun_phrase_token_shape(phrase_text, part_of_speech_tags_by_lower_text):
    """Return True when every token looks like a noun-phrase content word in the plot."""

    has_noun_or_proper_noun_token = False

    for phrase_token in phrase_text.strip().lower().split():
        part_of_speech_tags_for_lower_text = \
            part_of_speech_tags_by_lower_text.get(phrase_token)

        if part_of_speech_tags_for_lower_text is None:
            return False

        if part_of_speech_tags_for_lower_text.isdisjoint(_NOUN_PHRASE_PART_OF_SPEECH_TAGS):
            return False

        if part_of_speech_tags_for_lower_text.intersection({
                "NOUN",
                "PROPN",
        }):
            has_noun_or_proper_noun_token = True

    return has_noun_or_proper_noun_token


def _is_topic_phrase(
        phrase_text,
        proper_noun_tokens,
        pseudo_cue_records,
        part_of_speech_tags_by_lower_text,
        plot_tokens,
        token_lemmas_by_lower_text):
    """Return True when phrase_text looks like a topical keyphrase rather than plot glue."""

    import movie_keywords.plot_themes

    normalized_phrase_text = phrase_text.strip().lower()
    phrase_tokens = normalized_phrase_text.split()
    keyphrase_ngram_range = movie_keywords.config.plot_topics.KEYPHRASE_NGRAM_RANGE

    if phrase_tokens[0] in movie_keywords.config.plot_themes.THEME_PHRASE_EDGE_TOKENS:
        return False

    if phrase_tokens[-1] in movie_keywords.config.plot_themes.THEME_PHRASE_EDGE_TOKENS:
        return False

    if not phrase_tokens_are_contiguous_in_plot_tokens(
            normalized_phrase_text,
            plot_tokens):
        return False

    if _phrase_has_plot_summary_verb_lemma(
            phrase_text,
            token_lemmas_by_lower_text):
        return False

    if _phrase_has_descriptor_or_role_shape(phrase_text):
        return False

    if not movie_keywords.plot_themes._is_valid_theme_phrase(
            phrase_text,
            proper_noun_tokens,
            pseudo_cue_records,
            minimum_phrase_token_count=keyphrase_ngram_range[0],
            maximum_phrase_token_count=keyphrase_ngram_range[1]):
        return False

    if _phrase_has_plot_verb_only_token(
            phrase_text,
            part_of_speech_tags_by_lower_text):
        return False

    if not _phrase_has_noun_phrase_token_shape(
            phrase_text,
            part_of_speech_tags_by_lower_text):
        return False

    for phrase_token in phrase_text.strip().lower().split():
        if phrase_token in movie_keywords.config.plot_topics.TOPIC_PHRASE_WEAK_TOKENS:
            return False

    return True


def _drop_subsumed_phrases_prefer_longer(phrase_score_pairs):
    """Drop shorter phrases subsumed by a longer phrase in the same list."""

    import movie_keywords.plot_themes

    sorted_by_length_phrase_score_pairs = sorted(
        phrase_score_pairs,
        key=lambda phrase_score_pair: len(phrase_score_pair[0].split()),
        reverse=True)
    kept_phrase_score_pairs = []

    for phrase_text, phrase_score in sorted_by_length_phrase_score_pairs:
        phrase_tokens = phrase_text.strip().lower().split()
        is_subsumed = False

        for kept_phrase_text, _kept_phrase_score in kept_phrase_score_pairs:
            kept_phrase_tokens = kept_phrase_text.strip().lower().split()

            if movie_keywords.plot_themes._phrase_tokens_are_contiguous_subsequence(
                    phrase_tokens,
                    kept_phrase_tokens):
                is_subsumed = True
                break

        if not is_subsumed:
            kept_phrase_score_pairs.append((phrase_text, phrase_score))

    kept_phrase_score_pairs.sort(
        key=lambda phrase_score_pair: phrase_score_pair[1],
        reverse=True)

    return kept_phrase_score_pairs


def extract_topics_from_plot_plaintext(
        plot_plaintext,
        top_n=movie_keywords.config.plot_topics.DEFAULT_TOP_N,
        paragraphs_per_chunk=movie_keywords.config.plot_tags.DEFAULT_PARAGRAPHS_PER_CHUNK):
    """Extract open topic keyphrases from Wikipedia plot plaintext using KeyBERT."""

    pseudo_cue_records = movie_keywords.plot_tags.build_pseudo_cue_records_from_plot_plaintext(
        plot_plaintext)
    sentence_pseudo_cue_records = \
        build_sentence_pseudo_cue_records_from_plot_plaintext(plot_plaintext)
    tagging_paragraph_texts = [
        sentence_pseudo_cue_record["text"]
        for sentence_pseudo_cue_record in sentence_pseudo_cue_records]
    document_chunks = movie_keywords.plot_tags.build_document_chunks_from_pseudo_cue_records(
        pseudo_cue_records,
        paragraphs_per_chunk)

    if len(document_chunks) == 0:
        return []

    proper_noun_tokens = movie_keywords.plot_tags.collect_proper_noun_tokens_from_pseudo_cue_records(
        pseudo_cue_records)
    spacy_english_model = movie_keywords.plot_tags.load_spacy_english_model()
    part_of_speech_tags_by_lower_text = \
        movie_keywords.plot_tags.build_part_of_speech_tags_by_lower_text_from_tagging_paragraph_texts(
            tagging_paragraph_texts,
            spacy_english_model)
    token_lemmas_by_lower_text = \
        build_token_lemmas_by_lower_text_from_tagging_paragraph_texts(
            tagging_paragraph_texts,
            spacy_english_model)
    plot_tokens = tokenize_plot_plaintext_for_phrase_matching(plot_plaintext)
    candidate_phrases = collect_topic_candidate_phrases_from_sentence_pseudo_cue_records(
        sentence_pseudo_cue_records,
        tagging_paragraph_texts,
        proper_noun_tokens,
        pseudo_cue_records,
        part_of_speech_tags_by_lower_text,
        plot_tokens,
        token_lemmas_by_lower_text)

    if len(candidate_phrases) == 0:
        return []

    ranked_candidate_phrases = _rank_candidate_phrases_by_paragraph_frequency(
        candidate_phrases,
        tagging_paragraph_texts)

    keyword_model = movie_keywords.plot_tags.load_keybert_model()
    topic_score_pairs_by_chunk = []
    internal_top_n = top_n * movie_keywords.config.plot_topics.INTERNAL_CANDIDATE_MULTIPLIER
    keyphrase_ngram_range = movie_keywords.config.plot_topics.KEYPHRASE_NGRAM_RANGE

    for document_chunk in document_chunks:
        chunk_topic_score_pairs = keyword_model.extract_keywords(
            document_chunk,
            candidates=ranked_candidate_phrases,
            keyphrase_ngram_range=keyphrase_ngram_range,
            stop_words="english",
            use_mmr=True,
            diversity=movie_keywords.config.plot_topics.KEYBERT_DIVERSITY,
            top_n=internal_top_n)
        topic_score_pairs_by_chunk.append(chunk_topic_score_pairs)

    min_chunk_occurrences = movie_keywords.config.plot_topics.MIN_CHUNK_TOPIC_OCCURRENCES

    if len(document_chunks) < min_chunk_occurrences:
        min_chunk_occurrences = 1

    merged_topic_score_pairs = movie_keywords.plot_tags.merge_keyphrase_score_pairs_by_chunk_frequency(
        topic_score_pairs_by_chunk,
        top_n * movie_keywords.config.plot_topics.INTERNAL_CANDIDATE_MULTIPLIER,
        min_chunk_occurrences)

    general_topic_score_pairs = []

    for topic_text, topic_score in merged_topic_score_pairs:
        if _is_topic_phrase(
                topic_text,
                proper_noun_tokens,
                pseudo_cue_records,
                part_of_speech_tags_by_lower_text,
                plot_tokens,
                token_lemmas_by_lower_text):
            general_topic_score_pairs.append((topic_text, topic_score))

    deduped_topic_score_pairs = _drop_subsumed_phrases_prefer_longer(
        general_topic_score_pairs)

    return deduped_topic_score_pairs[:top_n]
