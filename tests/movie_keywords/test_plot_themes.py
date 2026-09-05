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


@mock.patch("movie_keywords.plot_themes._extract_theme_phrase_score_pairs_keybert")
def test_extract_themes_default_uses_ngrams_plot_phrases(mock_keybert_extract):
    """extract_themes_from_plot_plaintext defaults to plot n-gram theme phrases."""

    mock_keybert_extract.return_value = [
        ("dark comedy", 0.9),
    ]

    plot_plaintext = "A dark comedy about nihilism."

    theme_score_pairs = movie_keywords.plot_themes.extract_themes_from_plot_plaintext(
        plot_plaintext,
        "keybert",
        0.12)

    theme_texts = [theme_text for theme_text, _theme_score in theme_score_pairs]

    assert theme_texts == ["dark comedy"]
    mock_keybert_extract.assert_called_once()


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


@mock.patch("movie_keywords.plot_themes._extract_theme_phrase_score_pairs_embedded_vocabulary")
def test_extract_themes_unesco_uses_embedded_vocabulary(mock_embedded_vocabulary_extract):
    """extract_themes_from_plot_plaintext routes UNESCO tags through embedding scoring."""

    mock_embedded_vocabulary_extract.return_value = [
        ("education", 0.9),
    ]

    plot_plaintext = "A story about education reform."

    theme_score_pairs = movie_keywords.plot_themes.extract_themes_from_plot_plaintext(
        plot_plaintext,
        "keybert",
        0.30,
        tags_source="unesco",
        theme_tags_source="unesco")

    theme_texts = [theme_text for theme_text, _theme_score in theme_score_pairs]

    assert theme_texts == ["education"]
    mock_embedded_vocabulary_extract.assert_called_once_with(
        mock.ANY,
        "unesco")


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


@mock.patch(
    "movie_keywords.plot_themes._score_theme_candidate_phrases_with_keybert")
@mock.patch(
    "movie_keywords.plot_themes._rank_theme_candidate_phrases_by_paragraph_frequency")
@mock.patch(
    "movie_keywords.plot_themes.build_theme_candidate_phrases_from_tagging_paragraph_texts")
def test_extract_themes_keybert_path(
        mock_build_candidates,
        mock_rank_candidates,
        mock_score_candidates):
    """extract_themes_from_plot_plaintext keybert path uses KeyBERT scoring."""

    mock_build_candidates.return_value = [
        "financial fraud",
        "money laundering",
    ]
    mock_rank_candidates.return_value = [
        "financial fraud",
        "money laundering",
    ]
    mock_score_candidates.return_value = [
        ("financial fraud", 0.9),
        ("money laundering", 0.8),
    ]

    plot_plaintext = (
        "financial fraud investigation\n\n"
        "more financial fraud\n\n"
        "money laundering case")

    theme_score_pairs = movie_keywords.plot_themes.extract_themes_from_plot_plaintext(
        plot_plaintext,
        "keybert",
        0.35,
        tags_source="ngrams")

    theme_texts = [theme_text for theme_text, _theme_score in theme_score_pairs]

    assert theme_texts == ["financial fraud", "money laundering"]
    mock_score_candidates.assert_called_once()


@mock.patch("movie_keywords.plot_themes._score_theme_candidate_phrases_with_keybert")
@mock.patch("movie_keywords.plot_themes.collect_noun_chunk_phrases_from_pseudo_cue_records")
def test_extract_themes_dependent_path(
        mock_collect_noun_chunks,
        mock_score_candidates):
    """extract_themes_from_plot_plaintext dependent path uses spaCy noun chunks."""

    mock_collect_noun_chunks.return_value = [
        "financial fraud",
        "money laundering",
    ]
    mock_score_candidates.return_value = [
        ("financial fraud", 0.9),
        ("money laundering", 0.2),
    ]

    plot_plaintext = "financial fraud and money laundering."

    theme_score_pairs = movie_keywords.plot_themes.extract_themes_from_plot_plaintext(
        plot_plaintext,
        "dependent",
        0.35,
        tags_source="ngrams")

    theme_texts = [theme_text for theme_text, _theme_score in theme_score_pairs]

    assert theme_texts == ["financial fraud"]
    mock_collect_noun_chunks.assert_called_once()
    mock_score_candidates.assert_called_once()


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
        "keybert",
        0.35)

    assert theme_score_pairs == []


def test_extract_themes_from_plot_plaintext_rejects_unknown_method():
    """extract_themes_from_plot_plaintext raises for unsupported theme_method."""

    try:
        movie_keywords.plot_themes.extract_themes_from_plot_plaintext(
            "plot text",
            "invalid",
            0.35,
            tags_source="ngrams")
    except ValueError as error:
        assert "unsupported theme_method" in str(error)

        return

    raise AssertionError("expected ValueError for unsupported theme_method")


def test_extract_themes_from_plot_plaintext_rejects_unknown_tags_source():
    """extract_themes_from_plot_plaintext raises for unsupported tags_source."""

    try:
        movie_keywords.plot_themes.extract_themes_from_plot_plaintext(
            "plot text",
            "keybert",
            0.35,
            tags_source="invalid")
    except ValueError as error:
        assert "unsupported tags_source" in str(error)

        return

    raise AssertionError("expected ValueError for unsupported tags_source")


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


def test_resolve_tags_source_for_theme_tagging_maps_spacy_to_movielens():
    """resolve_tags_source_for_theme_tagging uses MovieLens themes for spaCy plot tags."""

    theme_tags_source = movie_keywords.plot_themes.resolve_tags_source_for_theme_tagging(
        movie_keywords.config.plot_themes.POS_TAGGING_AND_NOUN_PHRASES_SPACY_TAGS_SOURCE)

    assert theme_tags_source == "movielens"

    assert movie_keywords.plot_themes.resolve_tags_source_for_theme_tagging(
        "harvard_general_inquirer") == "harvard_general_inquirer"


def test_resolve_effective_theme_tags_source_uses_explicit_theme_tags():
    """resolve_effective_theme_tags_source honors --theme-tags over --tags mapping."""

    effective_theme_tags_source = movie_keywords.plot_themes.resolve_effective_theme_tags_source(
        movie_keywords.config.plot_themes.POS_TAGGING_AND_NOUN_PHRASES_SPACY_TAGS_SOURCE,
        "ngrams")

    assert effective_theme_tags_source == "ngrams"


def test_resolve_effective_theme_tags_source_defaults_to_ngrams():
    """resolve_effective_theme_tags_source defaults to ngrams when --theme-tags is omitted."""

    effective_theme_tags_source = movie_keywords.plot_themes.resolve_effective_theme_tags_source(
        movie_keywords.config.plot_themes.POS_TAGGING_AND_NOUN_PHRASES_SPACY_TAGS_SOURCE,
        None)

    assert effective_theme_tags_source == "ngrams"


@mock.patch("movie_keywords.plot_themes._extract_theme_phrase_score_pairs_keybert")
def test_extract_themes_from_plot_plaintext_uses_theme_tags_ngrams_when_set(
        mock_keybert_extract):
    """extract_themes_from_plot_plaintext uses --theme-tags ngrams for plot theme phrases."""

    mock_keybert_extract.return_value = [
        ("support group", 0.9),
    ]

    movie_keywords.plot_themes.extract_themes_from_plot_plaintext(
        "He attends a cancer support group.",
        "keybert",
        0.12,
        tags_source=movie_keywords.config.plot_themes.POS_TAGGING_AND_NOUN_PHRASES_SPACY_TAGS_SOURCE,
        theme_tags_source="ngrams")

    mock_keybert_extract.assert_called_once()


def test_extract_themes_from_plot_plaintext_rejects_unknown_theme_tags_source():
    """extract_themes_from_plot_plaintext raises for unsupported theme_tags_source."""

    try:
        movie_keywords.plot_themes.extract_themes_from_plot_plaintext(
            "plot text",
            "keybert",
            0.35,
            theme_tags_source="invalid")
    except ValueError as error:
        assert "unsupported theme_tags_source" in str(error)

        return

    raise AssertionError("expected ValueError for unsupported theme_tags_source")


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


@mock.patch("movie_keywords.plot_themes._extract_theme_phrase_score_pairs_embedded_vocabulary")
def test_extract_themes_from_plot_plaintext_uses_movielens_when_theme_tags_is_movielens(
        mock_embedded_vocabulary_extract):
    """extract_themes_from_plot_plaintext scores MovieLens when --theme-tags is movielens."""

    mock_embedded_vocabulary_extract.return_value = [
        ("violence", 0.9),
    ]

    movie_keywords.plot_themes.extract_themes_from_plot_plaintext(
        "He explores violence.",
        "keybert",
        0.35,
        tags_source=movie_keywords.config.plot_themes.POS_TAGGING_AND_NOUN_PHRASES_SPACY_TAGS_SOURCE,
        theme_tags_source="movielens")

    mock_embedded_vocabulary_extract.assert_called_once_with(
        mock.ANY,
        "movielens")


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
