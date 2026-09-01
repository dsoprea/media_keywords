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


def test_is_general_theme_tag_rejects_proper_nouns():
    """_is_general_theme_tag rejects tokens that look like names."""

    assert movie_keywords.plot_tags._is_general_theme_tag(
        "tyler",
        {"tyler"},
    ) is False
    assert movie_keywords.plot_tags._is_general_theme_tag(
        "violence",
        set(),
    ) is True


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
