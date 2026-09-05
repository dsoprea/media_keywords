from unittest import mock

import movie_keywords.config.movielens_tags
import movie_keywords.config.plot_themes
import movie_keywords.config.unesco_tags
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


def test_is_valid_theme_phrase_accepts_three_word_phrase():
    """_is_valid_theme_phrase accepts phrases within the configured ngram range."""

    pseudo_cue_records = [
        {"text": "A long financial fraud investigation followed."},
    ]

    assert movie_keywords.plot_themes._is_valid_theme_phrase(
        "financial fraud investigation",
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


def test_filter_theme_phrase_score_pairs_by_threshold():
    """filter_theme_phrase_score_pairs_by_threshold drops low-scoring phrases."""

    phrase_score_pairs = [
        ("financial fraud", 0.9),
        ("money laundering", 0.2),
    ]

    filtered_phrase_score_pairs = \
        movie_keywords.plot_themes.filter_theme_phrase_score_pairs_by_threshold(
            phrase_score_pairs,
            0.35)
    filtered_phrase_texts = [
        phrase_text for phrase_text, phrase_score in filtered_phrase_score_pairs]

    assert filtered_phrase_texts == ["financial fraud"]


def test_finalize_theme_phrase_score_pairs_keeps_realistic_keybert_scores():
    """finalize_theme_phrase_score_pairs keeps prose-scale KeyBERT scores at default threshold."""

    pseudo_cue_records = [
        {"text": "He attends a cancer support group."},
        {"text": "The support group helps him sleep."},
    ]
    proper_noun_tokens = set()
    phrase_score_pairs = [
        ("support group", 0.1831),
        ("cancer support group", 0.1787),
        ("noise phrase", 0.05),
    ]

    finalized_phrase_score_pairs = movie_keywords.plot_themes.finalize_theme_phrase_score_pairs(
        phrase_score_pairs,
        movie_keywords.config.plot_themes.DERIVED_THEME_SCORE_THRESHOLD,
        proper_noun_tokens,
        pseudo_cue_records,
        "ngrams")
    finalized_phrase_texts = [
        phrase_text for phrase_text, phrase_score in finalized_phrase_score_pairs]

    assert finalized_phrase_texts == [
        "support group",
        "cancer support group",
    ]


@mock.patch("movie_keywords.plot_topics.extract_topics_from_plot_plaintext")
def test_extract_themes_from_plot_plaintext_uses_topic_score_pairs(mock_extract_topics):
    """extract_themes_from_plot_plaintext derives themes from plot topics."""

    mock_extract_topics.return_value = [
        ("dark comedy", 0.9),
    ]

    plot_plaintext = "A dark comedy about nihilism."

    theme_score_pairs = movie_keywords.plot_themes.extract_themes_from_plot_plaintext(
        plot_plaintext,
        movie_keywords.config.plot_themes.DEFAULT_THEME_SCORE_THRESHOLD)
    theme_texts = [theme_text for theme_text, _theme_score in theme_score_pairs]

    assert theme_texts == ["dark comedy"]
    mock_extract_topics.assert_called_once_with(
        plot_plaintext,
        top_n=movie_keywords.config.plot_themes.INTERNAL_EXTRACTION_CAP)


def test_select_theme_phrase_score_pairs_for_target_count_caps_at_maximum():
    """select_theme_phrase_score_pairs_for_target_count returns at most ten themes."""

    pseudo_cue_records = [
        {"text": "Financial fraud is uncovered in the city."},
        {"text": "More financial fraud spreads downtown."},
    ]
    proper_noun_tokens = set()
    phrase_score_pairs = [
        ("financial fraud", 0.90),
        ("money laundering", 0.89),
        ("cancer support", 0.88),
        ("corporate espionage", 0.87),
        ("dream sharing", 0.86),
        ("support group", 0.85),
        ("identity crisis", 0.84),
        ("return home", 0.83),
        ("real world", 0.82),
        ("memory loss", 0.81),
        ("shared dream", 0.80),
        ("fallen soldiers", 0.79),
    ]

    selected_phrase_score_pairs = \
        movie_keywords.plot_themes.select_theme_phrase_score_pairs_for_target_count(
            phrase_score_pairs,
            0.35,
            proper_noun_tokens,
            pseudo_cue_records)

    assert len(selected_phrase_score_pairs) == \
        movie_keywords.config.plot_themes.DEFAULT_THEME_MAX_COUNT


def test_select_theme_phrase_score_pairs_for_target_count_backfills_to_minimum():
    """select_theme_phrase_score_pairs_for_target_count backfills below-threshold themes to reach five."""

    pseudo_cue_records = [
        {"text": "Financial fraud is uncovered in the city."},
        {"text": "Money laundering continues across several banks."},
        {"text": "The cancer support group meets weekly downtown."},
        {"text": "Corporate espionage targets the technology company."},
        {"text": "Dream sharing technology enables corporate espionage."},
    ]
    proper_noun_tokens = set()
    phrase_score_pairs = [
        ("financial fraud", 0.5),
        ("money laundering", 0.2),
        ("cancer support group", 0.19),
        ("corporate espionage", 0.18),
        ("dream sharing", 0.17),
        ("support group", 0.16),
    ]

    selected_phrase_score_pairs = \
        movie_keywords.plot_themes.select_theme_phrase_score_pairs_for_target_count(
            phrase_score_pairs,
            0.39,
            proper_noun_tokens,
            pseudo_cue_records)
    selected_phrase_texts = [
        phrase_text for phrase_text, _phrase_score in selected_phrase_score_pairs]

    assert len(selected_phrase_texts) == \
        movie_keywords.config.plot_themes.DEFAULT_THEME_TARGET_MIN_COUNT
    assert selected_phrase_texts[0] == "financial fraud"


def test_extract_themes_from_topic_score_pairs_reuses_supplied_topics():
    """extract_themes_from_topic_score_pairs filters precomputed topic score pairs."""

    pseudo_cue_records = [
        {"text": "Financial fraud is uncovered."},
        {"text": "More financial fraud follows."},
        {"text": "Money laundering continues across several banks."},
        {"text": "The cancer support group meets weekly downtown."},
        {"text": "Corporate espionage targets the technology company."},
    ]
    proper_noun_tokens = set()
    topic_score_pairs = [
        ("financial fraud", 0.9),
        ("money laundering", 0.2),
        ("cancer support group", 0.19),
        ("corporate espionage", 0.18),
        ("dream sharing", 0.17),
        ("support group", 0.16),
    ]

    theme_score_pairs = movie_keywords.plot_themes.extract_themes_from_topic_score_pairs(
        topic_score_pairs,
        0.5,
        proper_noun_tokens,
        pseudo_cue_records)
    theme_texts = [theme_text for theme_text, _theme_score in theme_score_pairs]

    assert theme_texts == [
        "financial fraud",
        "money laundering",
        "cancer support group",
        "corporate espionage",
        "dream sharing",
    ]


def test_build_movielens_theme_candidate_phrases_returns_config_vocabulary():
    """build_movielens_theme_candidate_phrases returns embedded MovieLens tags."""

    movielens_candidate_phrases = movie_keywords.plot_themes.build_movielens_theme_candidate_phrases()

    assert len(movielens_candidate_phrases) == len(
        movie_keywords.config.movielens_tags.MOVIELENS_TAGS)
    assert movielens_candidate_phrases[0] == "007"


def test_build_embedded_vocabulary_theme_candidate_phrases_returns_unesco_tags():
    """build_embedded_vocabulary_theme_candidate_phrases returns embedded UNESCO tags."""

    unesco_candidate_phrases = \
        movie_keywords.plot_themes.build_embedded_vocabulary_theme_candidate_phrases(
            "unesco")

    assert len(unesco_candidate_phrases) == len(
        movie_keywords.config.unesco_tags.UNESCO_TAGS)
    assert unesco_candidate_phrases[0] == \
        movie_keywords.config.unesco_tags.UNESCO_TAGS[0]


@mock.patch("movie_keywords.plot_themes._load_embedded_vocabulary_tag_embeddings")
@mock.patch("movie_keywords.plot_tags.load_keybert_model")
def test_score_movielens_embedding_similarity_scores_every_vocabulary_tag(
        mock_load_keybert_model,
        mock_load_embedded_vocabulary_tag_embeddings):
    """MovieLens scoring embeds the full vocabulary, not only plot substrings."""

    mock_load_embedded_vocabulary_tag_embeddings.return_value = (
        [
            "alpha tag",
            "beta tag",
        ],
        [
            [1.0, 0.0],
            [0.0, 1.0],
        ],
    )
    fake_embedding_model = mock.Mock()
    fake_embedding_model.embed.return_value = [
        [1.0, 0.0],
        [0.0, 1.0],
    ]
    fake_keyword_model = mock.Mock()
    fake_keyword_model.model = fake_embedding_model
    mock_load_keybert_model.return_value = fake_keyword_model

    phrase_score_pairs = \
        movie_keywords.plot_themes._score_movielens_candidate_phrases_by_embedding_similarity(
            [
                "plot chunk one",
                "plot chunk two",
            ])

    phrase_texts = [phrase_text for phrase_text, _phrase_score in phrase_score_pairs]

    assert phrase_texts == [
        "alpha tag",
        "beta tag",
    ]
    assert len(phrase_score_pairs) == 2


def test_build_theme_candidate_phrases_from_tagging_paragraph_texts_uses_min_df_one_for_short_plots():
    """build_theme_candidate_phrases_from_tagging_paragraph_texts accepts short plots."""

    tagging_paragraph_texts = [
        "The Narrator is a depressed insomniac.",
        "He meets Tyler Durden on a business trip.",
        "They form an underground fight club.",
    ]

    candidate_phrases = \
        movie_keywords.plot_themes.build_theme_candidate_phrases_from_tagging_paragraph_texts(
            tagging_paragraph_texts)

    assert len(candidate_phrases) > 0


def test_extract_themes_from_plot_plaintext_returns_empty_for_blank_plot():
    """extract_themes_from_plot_plaintext returns an empty list for blank plot text."""

    theme_score_pairs = movie_keywords.plot_themes.extract_themes_from_plot_plaintext(
        "   ",
        0.35)

    assert theme_score_pairs == []


@mock.patch("movie_keywords.plot_themes._extract_theme_phrase_score_pairs_embedded_vocabulary")
def test_extract_vocabulary_tag_score_pairs_from_plot_plaintext_uses_tags_source(
        mock_embedded_vocabulary_extract):
    """extract_vocabulary_tag_score_pairs_from_plot_plaintext scores the --tags vocabulary."""

    mock_embedded_vocabulary_extract.return_value = [
        ("GREEK", 0.9),
        ("GODDESS", 0.8),
        ("WASH#1", 0.2),
    ]

    plot_plaintext = "A Greek goddess washes ashore."

    tag_score_pairs = \
        movie_keywords.plot_themes.extract_vocabulary_tag_score_pairs_from_plot_plaintext(
            plot_plaintext,
            "harvard_general_inquirer",
            0.30,
            2)

    tag_texts = [tag_text for tag_text, _tag_score in tag_score_pairs]

    assert tag_texts == [
        "GREEK",
        "GODDESS",
    ]
    mock_embedded_vocabulary_extract.assert_called_once_with(
        mock.ANY,
        "harvard_general_inquirer")


def test_extract_pos_tagging_and_noun_phrases_spacy_tag_score_pairs_from_plot_plaintext():
    """spaCy POS and noun-phrase extraction returns ranked descriptive plot tags."""

    plot_plaintext = (
        "A Greek goddess washes ashore in Greece. "
        "The goddess brings ancient secrets.")

    tag_score_pairs = \
        movie_keywords.plot_themes.extract_pos_tagging_and_noun_phrases_spacy_tag_score_pairs_from_plot_plaintext(
            plot_plaintext,
            top_n=10)
    tag_texts = [tag_text for tag_text, _tag_score in tag_score_pairs]

    assert "goddess" in tag_texts
    assert "greek" in tag_texts
    assert "ancient secrets" in tag_texts
    assert "washes" not in tag_texts


def test_extract_vocabulary_tag_score_pairs_from_plot_plaintext_rejects_spacy_tags_source():
    """extract_vocabulary_tag_score_pairs_from_plot_plaintext rejects spaCy plot tags."""

    try:
        movie_keywords.plot_themes.extract_vocabulary_tag_score_pairs_from_plot_plaintext(
            "plot text",
            movie_keywords.config.plot_themes.POS_TAGGING_AND_NOUN_PHRASES_SPACY_TAGS_SOURCE,
            0.30,
            2)
    except ValueError as error:
        assert "pos_tagging_and_noun_phrases_spacy" in str(error)

        return

    raise AssertionError("expected ValueError for pos_tagging_and_noun_phrases_spacy tags_source")
