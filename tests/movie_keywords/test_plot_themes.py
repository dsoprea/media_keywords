from unittest import mock

import movie_keywords.plot_themes


def test_is_valid_theme_phrase_rejects_proper_noun_tokens():
    """_is_valid_theme_phrase rejects phrases containing proper noun tokens."""

    pseudo_cue_records = [
        {"text": "Tyler Durden leads the fight club."},
    ]

    assert movie_keywords.plot_themes._is_valid_theme_phrase(
        "tyler durden",
        {"tyler", "durden"},
        pseudo_cue_records) is False
    assert movie_keywords.plot_themes._is_valid_theme_phrase(
        "fight club",
        set(),
        pseudo_cue_records) is True


def test_is_valid_theme_phrase_rejects_title_case_names():
    """_is_valid_theme_phrase rejects phrases that appear as title-cased names."""

    pseudo_cue_records = [
        {"text": "Christian Wolff left town."},
    ]

    assert movie_keywords.plot_themes._is_valid_theme_phrase(
        "christian wolff",
        set(),
        pseudo_cue_records) is False
    assert movie_keywords.plot_themes._is_valid_theme_phrase(
        "financial fraud",
        set(),
        pseudo_cue_records) is True


def test_drop_subsumed_phrases_removes_shorter_overlapping_phrases():
    """_drop_subsumed_phrases keeps the higher-scoring longer phrase."""

    phrase_score_pairs = [
        ("comprised long hours", 0.5),
        ("comprised long", 0.4),
        ("financial fraud", 0.9),
    ]

    deduped_phrase_score_pairs = movie_keywords.plot_themes._drop_subsumed_phrases(
        phrase_score_pairs)
    deduped_phrase_texts = [
        phrase_text for phrase_text, phrase_score in deduped_phrase_score_pairs]

    assert "financial fraud" in deduped_phrase_texts
    assert "comprised long hours" in deduped_phrase_texts
    assert "comprised long" not in deduped_phrase_texts


def test_build_tag_adjacent_phrase_score_pairs_scores_recurring_phrases():
    """_build_tag_adjacent_phrase_score_pairs ranks recurring tag-adjacent bigrams."""

    tagging_paragraph_texts = [
        "financial fraud investigation",
        "more financial fraud",
        "money laundering case",
        "another financial fraud",
        "money laundering again",
    ]
    tag_score_by_text = {
        "financial": 0.5,
        "fraud": 0.4,
        "money": 0.3,
        "laundering": 0.3,
    }

    phrase_score_pairs = \
        movie_keywords.plot_themes._build_tag_adjacent_phrase_score_pairs(
            tagging_paragraph_texts,
            tag_score_by_text,
            set(),
            [])

    phrase_texts = [phrase_text for phrase_text, phrase_score in phrase_score_pairs]

    assert phrase_texts[0] == "financial fraud"
    assert "money laundering" in phrase_texts


@mock.patch("movie_keywords.plot_themes._build_tag_score_by_text")
def test_extract_themes_from_plot_plaintext_returns_ranked_phrases(
        mock_build_tag_score_by_text):
    """extract_themes_from_plot_plaintext returns ranked tag-adjacent theme phrases."""

    mock_build_tag_score_by_text.return_value = {
        "financial": 0.5,
        "fraud": 0.4,
        "money": 0.3,
        "laundering": 0.3,
    }

    plot_plaintext = (
        "financial fraud investigation\n\n"
        "more financial fraud\n\n"
        "money laundering case\n\n"
        "another financial fraud\n\n"
        "money laundering again"
    )

    theme_score_pairs = movie_keywords.plot_themes.extract_themes_from_plot_plaintext(
        plot_plaintext,
        top_n=2)

    theme_texts = [theme_text for theme_text, _theme_score in theme_score_pairs]

    assert theme_texts == ["financial fraud", "money laundering"]


def test_extract_themes_from_plot_plaintext_returns_empty_for_blank_plot():
    """extract_themes_from_plot_plaintext returns an empty list for blank plot text."""

    theme_score_pairs = movie_keywords.plot_themes.extract_themes_from_plot_plaintext(
        "   ",
        top_n=5)

    assert theme_score_pairs == []
