from unittest import mock

import movie_keywords.plot_tags


def test_build_pseudo_cue_records_from_plot_plaintext_splits_paragraphs():
    """build_pseudo_cue_records_from_plot_plaintext splits on blank lines."""

    plot_plaintext = "First paragraph.\n\nSecond paragraph."

    pseudo_cue_records = movie_keywords.plot_tags.build_pseudo_cue_records_from_plot_plaintext(
        plot_plaintext)

    assert len(pseudo_cue_records) == 2
    assert pseudo_cue_records[0]["text"] == "First paragraph."
    assert pseudo_cue_records[1]["text"] == "Second paragraph."


def test_build_pseudo_cue_records_from_plot_plaintext_splits_short_single_paragraph():
    """build_pseudo_cue_records_from_plot_plaintext splits one short paragraph into sentences."""

    plot_plaintext = "First sentence. Second sentence."

    pseudo_cue_records = movie_keywords.plot_tags.build_pseudo_cue_records_from_plot_plaintext(
        plot_plaintext)

    assert len(pseudo_cue_records) == 2
    assert pseudo_cue_records[0]["text"] == "First sentence."
    assert pseudo_cue_records[1]["text"] == "Second sentence."


def test_build_pseudo_cue_records_from_plot_plaintext_returns_empty_for_blank():
    """build_pseudo_cue_records_from_plot_plaintext returns an empty list for blank input."""

    pseudo_cue_records = movie_keywords.plot_tags.build_pseudo_cue_records_from_plot_plaintext(
        "   ")

    assert pseudo_cue_records == []


def test_collect_proper_noun_tokens_ignores_sentence_initial_and_lowercase_forms():
    """collect_proper_noun_tokens_from_pseudo_cue_records ignores prose false positives."""

    pseudo_cue_records = [
        {
            "text": (
                "The Narrator meets Tyler Durden. "
                "They discuss an underground fight club."),
        },
    ]

    proper_noun_tokens = \
        movie_keywords.plot_tags.collect_proper_noun_tokens_from_pseudo_cue_records(
            pseudo_cue_records)

    assert "the" not in proper_noun_tokens
    assert "they" not in proper_noun_tokens
    assert "fight" not in proper_noun_tokens
    assert "tyler" in proper_noun_tokens
    assert "durden" in proper_noun_tokens


def test_distill_plot_tag_text_normalizes_case_and_separators():
    """distill_plot_tag_text lower-cases and single-space-joins alphanumeric words."""

    assert movie_keywords.plot_tags.distill_plot_tag_text("GREEK") == "greek"
    assert movie_keywords.plot_tags.distill_plot_tag_text("WASH#3") == "wash 3"
    assert movie_keywords.plot_tags.distill_plot_tag_text("  spaced   out! ") == "spaced out"
    assert movie_keywords.plot_tags.distill_plot_tag_text("independent film") == "independent film"


def test_build_distilled_plot_tag_texts_from_tag_score_pairs_dedupes_distilled_tags():
    """build_distilled_plot_tag_texts_from_tag_score_pairs keeps first score order per distilled tag."""

    tag_score_pairs = [
        ("GREEK", 0.9),
        ("greek", 0.8),
        ("GODDESS", 0.7),
        ("", 0.6),
        ("WASH#3", 0.5),
    ]

    distilled_tag_texts = \
        movie_keywords.plot_tags.build_distilled_plot_tag_texts_from_tag_score_pairs(
            tag_score_pairs)

    assert distilled_tag_texts == [
        "greek",
        "goddess",
        "wash 3",
    ]


def test_is_general_theme_tag_rejects_proper_nouns():
    """_is_general_theme_tag rejects tokens that look like names."""

    part_of_speech_tags_by_lower_text = {
        "tyler": {"PROPN"},
        "violence": {"NOUN"},
    }

    assert movie_keywords.plot_tags._is_general_theme_tag(
        "tyler",
        {"tyler"},
        part_of_speech_tags_by_lower_text) is False
    assert movie_keywords.plot_tags._is_general_theme_tag(
        "violence",
        set(),
        part_of_speech_tags_by_lower_text) is True


def test_is_descriptive_unigram_tag_in_plot_rejects_plot_verbs():
    """is_descriptive_unigram_tag_in_plot rejects tokens used only as verbs in plot."""

    spacy_english_model = movie_keywords.plot_tags.load_spacy_english_model()
    tagging_paragraph_texts = [
        "The sea washes him ashore and fate tells him what appears, including omens.",
    ]
    part_of_speech_tags_by_lower_text = \
        movie_keywords.plot_tags.build_part_of_speech_tags_by_lower_text_from_tagging_paragraph_texts(
            tagging_paragraph_texts,
            spacy_english_model)

    assert movie_keywords.plot_tags.is_descriptive_unigram_tag_in_plot(
        "sea",
        part_of_speech_tags_by_lower_text) is True
    assert movie_keywords.plot_tags.is_descriptive_unigram_tag_in_plot(
        "washes",
        part_of_speech_tags_by_lower_text) is False
    assert movie_keywords.plot_tags.is_descriptive_unigram_tag_in_plot(
        "tells",
        part_of_speech_tags_by_lower_text) is False
    assert movie_keywords.plot_tags.is_descriptive_unigram_tag_in_plot(
        "appears",
        part_of_speech_tags_by_lower_text) is False
    assert movie_keywords.plot_tags.is_descriptive_unigram_tag_in_plot(
        "including",
        part_of_speech_tags_by_lower_text) is False


@mock.patch("movie_keywords.plot_tags.load_keybert_model")
def test_extract_tags_from_plot_plaintext_returns_ranked_tags(mock_load_keybert_model):
    """extract_tags_from_plot_plaintext returns ranked KeyBERT tags for plot text."""

    mock_keyword_model = mock.Mock()
    mock_keyword_model.extract_keywords.return_value = [
        ("violence", 0.8),
        ("identity", 0.7),
    ]
    mock_load_keybert_model.return_value = mock_keyword_model

    plot_plaintext = (
        "The narrator joins a support group. "
        "He meets Tyler Durden and explores violence. "
        "The support group changes his identity."
    )

    tag_score_pairs = movie_keywords.plot_tags.extract_tags_from_plot_plaintext(
        plot_plaintext,
        top_n=2)

    tag_texts = [tag_text for tag_text, _tag_score in tag_score_pairs]

    assert tag_texts == ["violence", "identity"]


def test_extract_tags_from_plot_plaintext_returns_empty_for_blank_plot():
    """extract_tags_from_plot_plaintext returns an empty list for blank plot text."""

    tag_score_pairs = movie_keywords.plot_tags.extract_tags_from_plot_plaintext(
        "   ",
        top_n=5)

    assert tag_score_pairs == []


def test_build_tag_score_pairs_by_paragraph_frequency_ranks_by_document_frequency():
    """build_tag_score_pairs_by_paragraph_frequency ranks tags by paragraph hits."""

    candidate_tag_texts = [
        "goddess",
        "greek",
        "washes",
    ]
    tagging_paragraph_texts = [
        "A Greek goddess washes ashore.",
        "The goddess brings ancient secrets.",
    ]

    tag_score_pairs = movie_keywords.plot_tags.build_tag_score_pairs_by_paragraph_frequency(
        candidate_tag_texts,
        tagging_paragraph_texts)
    tag_texts = [tag_text for tag_text, _tag_score in tag_score_pairs]

    assert tag_texts == [
        "goddess",
        "greek",
        "washes",
    ]
    assert tag_score_pairs[0][1] == 2.0
