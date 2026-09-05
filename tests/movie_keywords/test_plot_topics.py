import builtins
from unittest import mock

import pytest

import movie_keywords.plot_tags
import movie_keywords.plot_topics


def test_is_topic_phrase_rejects_unigrams():
    """_is_topic_phrase rejects single-word candidates."""

    assert movie_keywords.plot_topics._is_topic_phrase(
        "accountant",
        set(),
        [],
        {},
        ["accountant"],
        {}) is False


def test_is_topic_phrase_accepts_multi_word_phrases():
    """_is_topic_phrase accepts multi-word topical phrases."""

    plot_tokens = movie_keywords.plot_topics.tokenize_plot_plaintext_for_phrase_matching(
        "Financial fraud is uncovered in the city.")

    assert movie_keywords.plot_topics._is_topic_phrase(
        "financial fraud",
        set(),
        [{"text": "Financial fraud is uncovered in the city."}],
        {
            "financial": {"ADJ", "NOUN"},
            "fraud": {"NOUN"},
        },
        plot_tokens,
        {}) is True


def test_is_topic_phrase_rejects_name_only_phrases():
    """_is_topic_phrase rejects phrases whose tokens are all proper nouns."""

    plot_tokens = movie_keywords.plot_topics.tokenize_plot_plaintext_for_phrase_matching(
        "Chris Braxton leads the investigation.")

    assert movie_keywords.plot_topics._is_topic_phrase(
        "chris braxton",
        {"chris", "braxton"},
        [],
        {},
        plot_tokens,
        {}) is False


def test_is_topic_phrase_rejects_plot_glue_verbs():
    """_is_topic_phrase rejects phrases built around plot-summary verbs."""

    part_of_speech_tags_by_lower_text = {
        "insomnia": {"NOUN"},
        "meets": {"VERB"},
        "strange": {"ADJ"},
        "narrator": {"NOUN"},
        "discovers": {"VERB"},
    }
    insomnia_plot_tokens = movie_keywords.plot_topics.tokenize_plot_plaintext_for_phrase_matching(
        "A man with insomnia meets a strange salesman.")
    narrator_plot_tokens = movie_keywords.plot_topics.tokenize_plot_plaintext_for_phrase_matching(
        "The narrator discovers the truth.")

    assert movie_keywords.plot_topics._is_topic_phrase(
        "insomnia meets strange",
        set(),
        [{"text": "A man with insomnia meets a strange salesman."}],
        part_of_speech_tags_by_lower_text,
        insomnia_plot_tokens,
        {"meets": "meet"}) is False
    assert movie_keywords.plot_topics._is_topic_phrase(
        "narrator discovers",
        set(),
        [{"text": "The narrator discovers the truth."}],
        part_of_speech_tags_by_lower_text,
        narrator_plot_tokens,
        {"discovers": "discover"}) is False


def test_is_topic_phrase_rejects_character_descriptor_phrases():
    """_is_topic_phrase rejects role and casting-style descriptor phrases."""

    plot_tokens = movie_keywords.plot_topics.tokenize_plot_plaintext_for_phrase_matching(
        "A beautiful stranger leads a reluctant son through an elaborate deception.")

    assert movie_keywords.plot_topics._is_topic_phrase(
        "beautiful stranger",
        set(),
        [],
        {
            "beautiful": {"ADJ"},
            "stranger": {"NOUN"},
        },
        plot_tokens,
        {}) is False
    assert movie_keywords.plot_topics._is_topic_phrase(
        "reluctant son",
        set(),
        [],
        {
            "reluctant": {"ADJ"},
            "son": {"NOUN"},
        },
        plot_tokens,
        {}) is False
    assert movie_keywords.plot_topics._is_topic_phrase(
        "elaborate deception",
        set(),
        [],
        {
            "elaborate": {"ADJ"},
            "deception": {"NOUN"},
        },
        plot_tokens,
        {}) is False


def test_build_topic_phrase_candidates_from_noun_chunk_anchors_on_head():
    """_build_topic_phrase_candidates_from_noun_chunk keeps head-anchored spans only."""

    spacy_english_model = movie_keywords.plot_tags.load_spacy_english_model()
    spacy_document = spacy_english_model(
        "A nameless insomniac office worker joins an underground fight club.")

    noun_chunk = next(spacy_document.noun_chunks)
    candidate_phrases = movie_keywords.plot_topics._build_topic_phrase_candidates_from_noun_chunk(
        noun_chunk)

    assert "office worker" in candidate_phrases
    assert "nameless insomniac office" not in candidate_phrases


def test_tokenize_plot_plaintext_for_phrase_matching_splits_hyphenated_words():
    """tokenize_plot_plaintext_for_phrase_matching splits hyphenated tokens for matching."""

    plot_tokens = movie_keywords.plot_topics.tokenize_plot_plaintext_for_phrase_matching(
        "An evil cyber-intelligence controls the network.")

    assert plot_tokens == [
        "an",
        "evil",
        "cyber",
        "intelligence",
        "controls",
        "the",
        "network",
    ]
    assert movie_keywords.plot_topics.phrase_tokens_are_contiguous_in_plot_tokens(
        "cyber intelligence",
        plot_tokens) is True


def test_is_topic_phrase_rejects_stop_word_stripped_false_ngrams():
    """_is_topic_phrase rejects phrases that only align after sklearn stop-word removal."""

    plot_plaintext = (
        "A thief plants an idea into the mind of a CEO, but his tragic past may doom "
        "the project.")
    plot_tokens = movie_keywords.plot_topics.tokenize_plot_plaintext_for_phrase_matching(
        plot_plaintext)
    part_of_speech_tags_by_lower_text = {
        "idea": {"NOUN"},
        "mind": {"NOUN"},
        "tragic": {"ADJ"},
        "past": {"NOUN"},
    }

    assert movie_keywords.plot_topics.phrase_tokens_are_contiguous_in_plot_tokens(
        "idea mind tragic",
        plot_tokens) is False
    assert movie_keywords.plot_topics._is_topic_phrase(
        "idea mind tragic",
        set(),
        [{"text": plot_plaintext}],
        part_of_speech_tags_by_lower_text,
        plot_tokens,
        {}) is False
    assert movie_keywords.plot_topics._is_topic_phrase(
        "tragic past",
        set(),
        [{"text": plot_plaintext}],
        {
            "tragic": {"ADJ"},
            "past": {"NOUN"},
        },
        plot_tokens,
        {}) is True


def test_normalize_noun_chunk_phrase_text_strips_leading_determiners():
    """_normalize_noun_chunk_phrase_text removes leading determiners and punctuation."""

    normalized_phrase_text = movie_keywords.plot_topics._normalize_noun_chunk_phrase_text(
        ": a corporate espionage")

    assert normalized_phrase_text == "corporate espionage"


def test_build_candidate_phrases_from_tagging_paragraph_texts_keeps_repeated_phrases():
    """build_candidate_phrases_from_tagging_paragraph_texts keeps phrases in multiple paragraphs."""

    tagging_paragraph_texts = [
        "money laundering case",
        "the autism diagnosis",
        "more money laundering",
        "taxes and fraud",
        "autism support group",
        "money and taxes",
        "autism and money",
        "autism diagnosis confirmed",
    ]

    candidate_phrases = \
        movie_keywords.plot_topics.build_candidate_phrases_from_tagging_paragraph_texts(
            tagging_paragraph_texts)

    assert "money laundering" in candidate_phrases
    assert "autism diagnosis" in candidate_phrases


@mock.patch("movie_keywords.plot_topics.build_token_lemmas_by_lower_text_from_tagging_paragraph_texts")
@mock.patch("movie_keywords.plot_tags.build_part_of_speech_tags_by_lower_text_from_tagging_paragraph_texts")
@mock.patch("movie_keywords.plot_tags.load_keybert_model")
@mock.patch(
    "movie_keywords.plot_topics.collect_topic_candidate_phrases_from_sentence_pseudo_cue_records",
    return_value=["financial fraud", "money laundering"])
def test_extract_topics_from_plot_plaintext_returns_topics_when_plot_has_two_chunks(
        mock_collect_topic_candidate_phrases_from_sentence_pseudo_cue_records,
        mock_load_keybert_model,
        mock_build_part_of_speech_tags_by_lower_text_from_tagging_paragraph_texts,
        mock_build_token_lemmas_by_lower_text_from_tagging_paragraph_texts):
    """extract_topics_from_plot_plaintext keeps topics when the plot forms only two chunks."""

    mock_build_token_lemmas_by_lower_text_from_tagging_paragraph_texts.return_value = {}
    mock_build_part_of_speech_tags_by_lower_text_from_tagging_paragraph_texts.return_value = {
        "financial": {"ADJ", "NOUN"},
        "fraud": {"NOUN"},
        "money": {"NOUN"},
        "laundering": {"NOUN"},
    }

    mock_keyword_model = mock.Mock()
    mock_keyword_model.extract_keywords.side_effect = [
        [("financial fraud", 0.8)],
        [("financial fraud", 0.6), ("money laundering", 0.4)],
    ]
    mock_load_keybert_model.return_value = mock_keyword_model

    plot_plaintext = "\n\n".join([
        "Financial fraud is uncovered in paragraph {index}.".format(index=index)
        for index in range(9)])

    topic_score_pairs = movie_keywords.plot_topics.extract_topics_from_plot_plaintext(
        plot_plaintext,
        top_n=5,
        paragraphs_per_chunk=8)

    topic_texts = [topic_text for topic_text, _topic_score in topic_score_pairs]

    assert "financial fraud" in topic_texts
    assert mock_keyword_model.extract_keywords.call_count == 2


@mock.patch("movie_keywords.plot_topics.build_token_lemmas_by_lower_text_from_tagging_paragraph_texts")
@mock.patch("movie_keywords.plot_tags.build_part_of_speech_tags_by_lower_text_from_tagging_paragraph_texts")
@mock.patch("movie_keywords.plot_tags.load_keybert_model")
@mock.patch(
    "movie_keywords.plot_topics.collect_topic_candidate_phrases_from_sentence_pseudo_cue_records",
    return_value=["financial fraud", "money laundering"])
def test_extract_topics_from_plot_plaintext_merges_chunk_results(
        mock_collect_topic_candidate_phrases_from_sentence_pseudo_cue_records,
        mock_load_keybert_model,
        mock_build_part_of_speech_tags_by_lower_text_from_tagging_paragraph_texts,
        mock_build_token_lemmas_by_lower_text_from_tagging_paragraph_texts):
    """extract_topics_from_plot_plaintext merges per-chunk KeyBERT output."""

    mock_build_token_lemmas_by_lower_text_from_tagging_paragraph_texts.return_value = {}
    mock_build_part_of_speech_tags_by_lower_text_from_tagging_paragraph_texts.return_value = {
        "financial": {"ADJ", "NOUN"},
        "fraud": {"NOUN"},
        "money": {"NOUN"},
        "laundering": {"NOUN"},
    }

    mock_keyword_model = mock.Mock()
    mock_keyword_model.extract_keywords.side_effect = [
        [("financial fraud", 0.4)],
        [("financial fraud", 0.8), ("money laundering", 0.3)],
    ]
    mock_load_keybert_model.return_value = mock_keyword_model

    plot_plaintext = (
        "Financial fraud is uncovered.\n\n"
        "Money laundering continues.\n\n"
        "The fraud spreads.\n\n"
        "More laundering follows.")

    topic_score_pairs = movie_keywords.plot_topics.extract_topics_from_plot_plaintext(
        plot_plaintext,
        top_n=2,
        paragraphs_per_chunk=2)

    assert topic_score_pairs[0][0] == "financial fraud"
    assert mock_keyword_model.extract_keywords.call_count == 2
    extract_keywords_kwargs = mock_keyword_model.extract_keywords.call_args.kwargs
    assert extract_keywords_kwargs["keyphrase_ngram_range"] == (2, 3)


@mock.patch("movie_keywords.plot_topics.build_token_lemmas_by_lower_text_from_tagging_paragraph_texts")
@mock.patch("movie_keywords.plot_tags.build_part_of_speech_tags_by_lower_text_from_tagging_paragraph_texts")
@mock.patch("movie_keywords.plot_tags.load_keybert_model")
@mock.patch(
    "movie_keywords.plot_topics.collect_topic_candidate_phrases_from_sentence_pseudo_cue_records",
    return_value=[
        "fight club",
        "insomnia meets strange",
        "underground fight club",
        "narrator discovers",
        "dissociative identity",
    ])
def test_extract_topics_from_plot_plaintext_filters_plot_glue_phrases(
        mock_collect_topic_candidate_phrases_from_sentence_pseudo_cue_records,
        mock_load_keybert_model,
        mock_build_part_of_speech_tags_by_lower_text_from_tagging_paragraph_texts,
        mock_build_token_lemmas_by_lower_text_from_tagging_paragraph_texts):
    """extract_topics_from_plot_plaintext drops plot-summary verb fragments."""

    mock_build_token_lemmas_by_lower_text_from_tagging_paragraph_texts.return_value = {}
    mock_build_part_of_speech_tags_by_lower_text_from_tagging_paragraph_texts.return_value = {
        "fight": {"NOUN"},
        "club": {"NOUN"},
        "insomnia": {"NOUN"},
        "meets": {"VERB"},
        "strange": {"ADJ"},
        "underground": {"ADJ"},
        "narrator": {"NOUN"},
        "discovers": {"VERB"},
        "dissociative": {"ADJ"},
        "identity": {"NOUN"},
    }
    mock_keyword_model = mock.Mock()
    mock_keyword_model.extract_keywords.return_value = [
        ("fight club", 0.9),
        ("insomnia meets strange", 0.8),
        ("underground fight club", 0.7),
        ("narrator discovers", 0.6),
        ("dissociative identity", 0.5),
    ]
    mock_load_keybert_model.return_value = mock_keyword_model

    plot_plaintext = (
        "A depressed man suffering from insomnia meets a strange soap salesman named "
        "Tyler Durden. They form an underground fight club that evolves into something "
        "much more. The narrator discovers Tyler is a dissociative identity.")

    topic_score_pairs = movie_keywords.plot_topics.extract_topics_from_plot_plaintext(
        plot_plaintext,
        top_n=10,
        paragraphs_per_chunk=8)
    topic_texts = [topic_text for topic_text, _topic_score in topic_score_pairs]

    assert "underground fight club" in topic_texts
    assert "dissociative identity" in topic_texts
    assert "insomnia meets strange" not in topic_texts
    assert "narrator discovers" not in topic_texts


def test_extract_topics_from_plot_plaintext_returns_empty_for_empty_plot():
    """extract_topics_from_plot_plaintext returns an empty list for empty input."""

    topic_score_pairs = movie_keywords.plot_topics.extract_topics_from_plot_plaintext(
        "",
        top_n=5)

    assert topic_score_pairs == []


def test_build_candidate_phrases_raises_clear_import_error_when_sklearn_missing():
    """build_candidate_phrases_from_tagging_paragraph_texts raises when sklearn is missing."""

    real_import = builtins.__import__

    def import_except_sklearn(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "sklearn.feature_extraction.text":
            raise ImportError("No module named 'sklearn'")

        return real_import(name, globals, locals, fromlist, level)

    with mock.patch("builtins.__import__", side_effect=import_except_sklearn):
        with pytest.raises(ImportError, match="scikit-learn is required for plot topics"):
            movie_keywords.plot_topics.build_candidate_phrases_from_tagging_paragraph_texts([
                "money laundering case",
                "more money laundering",
            ])
