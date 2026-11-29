import media_keywords.subtitle_topic_lexicon
import media_keywords.subtitle_topic_scan


def test_scan_topic_lexicon_counts_known_token():
    """Topic scan counts lexicon token hits in cue text."""

    lexicon_tokens = {"kill", "murder"}
    cue_records = [
        {
            "cue_number": 1,
            "start_second_absolute": 10.0,
            "stop_second_absolute": 12.0,
            "text": "They plan to kill him.",
        },
        {
            "cue_number": 2,
            "start_second_absolute": 20.0,
            "stop_second_absolute": 22.0,
            "text": "Murder is wrong.",
        },
    ]
    word_counts_by_token, topic_cue_records = \
        media_keywords.subtitle_topic_scan.scan_topic_lexicon_from_cue_records(
            cue_records,
            lexicon_tokens)

    assert word_counts_by_token == {"kill": 1, "murder": 1}
    assert len(topic_cue_records) == 2


def test_build_topic_overview_includes_temporal_fields():
    """Topic overview includes density and longest gap fields."""

    cue_records = [
        {
            "cue_number": 1,
            "start_second_absolute": 0.0,
            "stop_second_absolute": 10.0,
            "text": "kill kill",
        },
        {
            "cue_number": 2,
            "start_second_absolute": 100.0,
            "stop_second_absolute": 110.0,
            "text": "murder",
        },
    ]
    word_counts_by_token = {"kill": 2, "murder": 1}
    topic_cue_records = [
        {
            "cue_number": 1,
            "start_seconds": 0.0,
            "stop_seconds": 10.0,
            "words": ["kill"],
        },
        {
            "cue_number": 2,
            "start_seconds": 100.0,
            "stop_seconds": 110.0,
            "words": ["murder"],
        },
    ]
    overview = media_keywords.subtitle_topic_scan.build_topic_overview(
        cue_records,
        word_counts_by_token,
        topic_cue_records)

    assert overview["total_hit_count"] == 3
    assert overview["longest_gap_between_hit_cues_seconds"] == 100.0
    assert overview["fraction_of_subtitle_duration_with_hits"] > 0.0


def test_violence_lexicon_file_loads():
    """Violence lexicon asset loads non-empty token set."""

    tokens = media_keywords.subtitle_topic_lexicon.load_topic_lexicon_tokens("violence")

    assert "kill" in tokens
    assert "murder" in tokens