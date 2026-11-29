import media_keywords.config.keywords_llm
import media_keywords.subtitle_profanity_assessment


def test_build_profanity_assessment_returns_low_for_empty_tallies():
    """build_profanity_assessment maps zero hits to low severity."""

    overview = {
        "profanity_tallies": {},
        "total_profanity_hit_count": 0,
        "profanity_hits_per_thousand_words": 0.0,
    }
    assessment = media_keywords.subtitle_profanity_assessment.build_profanity_assessment(
        overview)

    assert assessment == {"profanity": "low"}


def test_classify_mild_overview_is_low_medium():
    """Mild-only tallies with low weighted score map to low-medium."""

    overview = {
        "profanity_tallies": {
            "damn": 2,
            "hell": 1,
        },
        "total_profanity_hit_count": 3,
        "profanity_hits_per_thousand_words": 500.0,
    }
    assessment = media_keywords.subtitle_profanity_assessment.build_profanity_assessment(
        overview)

    assert assessment == {"profanity": "low-medium"}


def test_classify_moderate_overview_without_strong_words_is_medium():
    """Moderate weighted score without strong words maps to medium."""

    overview = {
        "profanity_tallies": {
            "damn": 6,
            "hell": 6,
        },
        "total_profanity_hit_count": 12,
        "profanity_hits_per_thousand_words": 4.0,
    }
    assessment = media_keywords.subtitle_profanity_assessment.build_profanity_assessment(
        overview)

    assert assessment == {"profanity": "medium"}


def test_classify_accountant_like_overview_is_high():
    """Heavy tallies matching The Accountant magnitude map to high severity."""

    overview = {
        "profanity_tallies": {
            "ass": 2,
            "bitch": 3,
            "bullshit": 1,
            "cocks": 3,
            "crap": 1,
            "cum": 1,
            "damn": 2,
            "fart": 1,
            "fuck": 12,
            "fucked": 1,
            "fucking": 13,
            "god": 5,
            "goddamn": 2,
            "hell": 3,
            "kill": 7,
            "motherfucker": 3,
            "murder": 1,
            "opium": 1,
            "piss": 1,
            "pollock": 2,
            "prick": 1,
            "screw": 1,
            "shit": 9,
            "strip": 1,
            "thug": 1,
            "trashy": 1,
            "wang": 1,
        },
        "total_profanity_hit_count": 80,
        "profanity_hits_per_thousand_words": 8.47637211273575,
    }
    assessment = media_keywords.subtitle_profanity_assessment.build_profanity_assessment(
        overview)

    assert assessment == {"profanity": "high"}


def test_compute_weighted_profanity_score_uses_unknown_word_tier():
    """compute_weighted_profanity_score applies UNKNOWN_WORD_TIER for unmapped words."""

    profanity_tallies = {
        "damn": 2,
        "unlisted_example_word": 3,
    }
    weighted_score = \
        media_keywords.subtitle_profanity_assessment.compute_weighted_profanity_score(
            profanity_tallies)

    assert weighted_score == 5


def test_assessment_profanity_rating_is_valid_ordinal():
    """build_profanity_assessment profanity value is in CONTENT_SEVERITY_ORDINAL_WORDS."""

    overview = {
        "profanity_tallies": {"shit": 1},
        "total_profanity_hit_count": 1,
        "profanity_hits_per_thousand_words": 1.0,
    }
    assessment = media_keywords.subtitle_profanity_assessment.build_profanity_assessment(
        overview)

    assert assessment["profanity"] in \
        media_keywords.config.keywords_llm.CONTENT_SEVERITY_ORDINAL_WORDS