import json
from unittest import mock

import better_profanity

import media_keywords.subtitle_profanity


def _build_test_profanity_context():
    """Return a profanity checker and canonical words for unit tests."""

    profanity_checker = better_profanity.Profanity(words=["damn", "hell"])
    canonical_words = ["damn", "hell"]

    return profanity_checker, canonical_words


def test_find_profanity_words_in_text_returns_canonical_words_with_multiplicity():
    """find_profanity_words_in_text counts repeated profane tokens."""

    profanity_checker, canonical_words = _build_test_profanity_context()
    profanity_words = media_keywords.subtitle_profanity.find_profanity_words_in_text(
        "What the damn hell, damn it.",
        profanity_checker,
        canonical_words)

    assert profanity_words == ["damn", "hell", "damn"]


def test_find_profanity_words_in_text_returns_empty_list_for_clean_text():
    """find_profanity_words_in_text returns no hits when text is clean."""

    profanity_checker, canonical_words = _build_test_profanity_context()
    profanity_words = media_keywords.subtitle_profanity.find_profanity_words_in_text(
        "Hello there.",
        profanity_checker,
        canonical_words)

    assert profanity_words == []


@mock.patch("media_keywords.subtitle_profanity._get_default_profanity_context")
def test_build_profanity_word_counts_from_cue_records_aggregates_counts(
        mock_get_default_profanity_context):
    """build_profanity_word_counts_from_cue_records sums counts across cues."""

    mock_get_default_profanity_context.return_value = _build_test_profanity_context()
    cue_records = [
        {
            "cue_number": 1,
            "start_second_absolute": 1.0,
            "stop_second_absolute": 2.0,
            "text": "What the damn hell.",
        },
        {
            "cue_number": 2,
            "start_second_absolute": 3.0,
            "stop_second_absolute": 4.0,
            "text": "Damn again.",
        },
        {
            "cue_number": 3,
            "start_second_absolute": 5.0,
            "stop_second_absolute": 6.0,
            "text": "Clean line.",
        },
    ]

    word_counts_by_profanity_word = \
        media_keywords.subtitle_profanity.build_profanity_word_counts_from_cue_records(
            cue_records)

    assert word_counts_by_profanity_word == {
        "damn": 2,
        "hell": 1,
    }


@mock.patch("media_keywords.subtitle_profanity._get_default_profanity_context")
def test_build_profanity_cue_records_from_cue_records_omits_clean_cues(
        mock_get_default_profanity_context):
    """build_profanity_cue_records_from_cue_records keeps only profane cues."""

    mock_get_default_profanity_context.return_value = _build_test_profanity_context()
    cue_records = [
        {
            "cue_number": 1,
            "start_second_absolute": 1.0,
            "stop_second_absolute": 2.0,
            "text": "What the damn hell.",
        },
        {
            "cue_number": 2,
            "start_second_absolute": 3.0,
            "stop_second_absolute": 4.0,
            "text": "Clean line.",
        },
    ]

    profanity_cue_records = \
        media_keywords.subtitle_profanity.build_profanity_cue_records_from_cue_records(
            cue_records)

    assert profanity_cue_records == [{
        "cue_number": 1,
        "start_seconds": 1.0,
        "stop_seconds": 2.0,
        "words": ["damn", "hell"],
    }]


@mock.patch("media_keywords.subtitle_profanity._get_default_profanity_context")
def test_build_profanity_word_counts_from_cue_records_returns_empty_dict_for_clean_input(
        mock_get_default_profanity_context):
    """build_profanity_word_counts_from_cue_records returns {} when no profanity."""

    mock_get_default_profanity_context.return_value = _build_test_profanity_context()
    cue_records = [
        {
            "cue_number": 1,
            "start_second_absolute": 1.0,
            "stop_second_absolute": 2.0,
            "text": "Hello there.",
        },
    ]

    word_counts_by_profanity_word = \
        media_keywords.subtitle_profanity.build_profanity_word_counts_from_cue_records(
            cue_records)

    assert word_counts_by_profanity_word == {}


@mock.patch("media_keywords.subtitle_profanity._get_default_profanity_context")
@mock.patch("media_keywords.cli_progress.StderrProgressBar")
def test_scan_profanity_from_cue_records_advances_progress_bar_per_cue(
        mock_stderr_progress_bar_class,
        mock_get_default_profanity_context):
    """scan_profanity_from_cue_records advances tqdm once per cue when enabled."""

    mock_get_default_profanity_context.return_value = _build_test_profanity_context()
    progress_bar = mock.Mock()
    mock_stderr_progress_bar_class.return_value = progress_bar
    cue_records = [
        {
            "cue_number": 1,
            "start_second_absolute": 1.0,
            "stop_second_absolute": 2.0,
            "text": "What the damn hell.",
        },
        {
            "cue_number": 2,
            "start_second_absolute": 3.0,
            "stop_second_absolute": 4.0,
            "text": "Clean line.",
        },
    ]

    word_counts_by_profanity_word, profanity_cue_records = \
        media_keywords.subtitle_profanity.scan_profanity_from_cue_records(
            cue_records,
            show_progress=True)

    assert word_counts_by_profanity_word == {
        "damn": 1,
        "hell": 1,
    }
    assert profanity_cue_records == [{
        "cue_number": 1,
        "start_seconds": 1.0,
        "stop_seconds": 2.0,
        "words": ["damn", "hell"],
    }]
    mock_stderr_progress_bar_class.assert_called_once_with(2)
    assert progress_bar.advance.call_args_list == [
        mock.call("cue 1"),
        mock.call("cue 2"),
    ]
    progress_bar.finish.assert_called_once_with()


def test_format_offset_label_formats_hours_minutes_seconds_milliseconds():
    """format_offset_label returns HH:MM:SS.mmm for playback offsets."""

    offset_label = media_keywords.subtitle_profanity.format_offset_label(780.667)

    assert offset_label == "00:13:00.667"


def test_format_profanity_cue_records_table_sorts_by_start_offset():
    """format_profanity_cue_records_table sorts rows by start_seconds."""

    table_text = media_keywords.subtitle_profanity.format_profanity_cue_records_table([
        {
            "cue_number": 2,
            "start_seconds": 780.667,
            "stop_seconds": 782.0,
            "words": ["hell"],
        },
        {
            "cue_number": 1,
            "start_seconds": 1.5,
            "stop_seconds": 2.25,
            "words": ["damn", "hell"],
        },
    ])

    assert "Cue" in table_text
    assert "Time Offset" in table_text
    assert "Stop" in table_text
    assert "Words" in table_text
    assert "00:00:01.500" in table_text
    assert "00:00:02.250" in table_text
    assert "00:13:00.667" in table_text
    assert "damn, hell" in table_text
    assert table_text.index("00:00:01.500") < table_text.index("00:13:00.667")


def test_build_subtitle_span_statistics_from_cue_records_returns_span_and_word_count():
    """build_subtitle_span_statistics_from_cue_records spans first start to last stop."""

    cue_records = [
        {
            "cue_number": 1,
            "start_second_absolute": 10.0,
            "stop_second_absolute": 12.0,
            "text": "Hello friend.",
        },
        {
            "cue_number": 2,
            "start_second_absolute": 100.0,
            "stop_second_absolute": 105.0,
            "text": "Goodbye now.",
        },
    ]
    span_statistics = \
        media_keywords.subtitle_profanity.build_subtitle_span_statistics_from_cue_records(
            cue_records)

    assert span_statistics == {
        "total_cue_count": 2,
        "total_subtitle_duration_seconds": 95.0,
        "total_word_count": 4,
    }


def test_build_subtitle_span_statistics_from_cue_records_returns_zeros_for_empty_input():
    """build_subtitle_span_statistics_from_cue_records returns zeros when no cues."""

    span_statistics = \
        media_keywords.subtitle_profanity.build_subtitle_span_statistics_from_cue_records(
            [])

    assert span_statistics == {
        "total_cue_count": 0,
        "total_subtitle_duration_seconds": 0.0,
        "total_word_count": 0,
    }


def test_build_profanity_overview_computes_density_metrics_from_scan_results():
    """build_profanity_overview merges span stats, tallies, and derived rank fields."""

    cue_records = [
        {
            "cue_number": 1,
            "start_second_absolute": 0.0,
            "stop_second_absolute": 30.0,
            "text": "What the damn hell.",
        },
        {
            "cue_number": 2,
            "start_second_absolute": 30.0,
            "stop_second_absolute": 60.0,
            "text": "Damn again.",
        },
    ]
    word_counts_by_profanity_word = {
        "damn": 2,
        "hell": 1,
    }
    profanity_cue_records = [
        {
            "cue_number": 1,
            "start_seconds": 0.0,
            "stop_seconds": 30.0,
            "words": ["damn", "hell"],
        },
        {
            "cue_number": 2,
            "start_seconds": 30.0,
            "stop_seconds": 60.0,
            "words": ["damn"],
        },
    ]
    overview = media_keywords.subtitle_profanity.build_profanity_overview(
        cue_records,
        word_counts_by_profanity_word,
        profanity_cue_records)

    assert overview["total_cue_count"] == 2
    assert overview["total_word_count"] == 6
    assert overview["total_subtitle_duration_seconds"] == 60.0
    assert overview["profanity_tallies"] == word_counts_by_profanity_word
    assert overview["profanity_cue_count"] == 2
    assert overview["total_profanity_hit_count"] == 3
    assert overview["unique_profanity_word_count"] == 2
    assert overview["profanity_hits_per_thousand_words"] == \
        1000.0 * 3.0 / 6.0
    assert overview["profanity_hits_per_minute"] == 3.0
    assert overview["first_profanity_start_seconds"] == 0.0
    assert overview["last_profanity_start_seconds"] == 30.0


def test_build_profanity_overview_returns_null_profanity_timestamps_for_clean_scan():
    """build_profanity_overview sets profanity timestamps to null when no hits."""

    cue_records = [
        {
            "cue_number": 1,
            "start_second_absolute": 1.0,
            "stop_second_absolute": 2.0,
            "text": "Hello there.",
        },
    ]
    overview = media_keywords.subtitle_profanity.build_profanity_overview(
        cue_records,
        {},
        [])

    assert overview["profanity_cue_count"] == 0
    assert overview["total_profanity_hit_count"] == 0
    assert overview["profanity_hits_per_thousand_words"] == 0.0
    assert overview["profanity_hits_per_minute"] == 0.0
    assert overview["first_profanity_start_seconds"] is None
    assert overview["last_profanity_start_seconds"] is None


def test_build_profanity_report_sorts_instances_by_start_seconds():
    """build_profanity_report places instances in playback order."""

    cue_records = [
        {
            "cue_number": 1,
            "start_second_absolute": 0.0,
            "stop_second_absolute": 1.0,
            "text": "Damn.",
        },
    ]
    profanity_cue_records = [
        {
            "cue_number": 2,
            "start_seconds": 10.0,
            "stop_seconds": 11.0,
            "words": ["hell"],
        },
        {
            "cue_number": 1,
            "start_seconds": 1.0,
            "stop_seconds": 2.0,
            "words": ["damn"],
        },
    ]
    profanity_report = media_keywords.subtitle_profanity.build_profanity_report(
        {"damn": 1, "hell": 1},
        profanity_cue_records,
        cue_records)

    assert profanity_report["instances"][0]["start_seconds"] == 1.0
    assert profanity_report["instances"][1]["start_seconds"] == 10.0
    assert "overview" in profanity_report
    assert profanity_report["assessment"] == {"profanity": "low-medium"}


def test_format_profanity_report_json_writes_pretty_sorted_json_with_trailing_newline():
    """format_profanity_report_json emits one pretty JSON document."""

    profanity_report = {
        "assessment": {"profanity": "low-medium"},
        "instances": [{
            "cue_number": 1,
            "start_seconds": 1.0,
            "stop_seconds": 2.0,
            "words": ["damn"],
        }],
        "overview": {
            "profanity_cue_count": 1,
            "profanity_tallies": {"damn": 1},
            "total_profanity_hit_count": 1,
            "total_word_count": 2,
        },
    }
    json_text = media_keywords.subtitle_profanity.format_profanity_report_json(
        profanity_report)
    parsed_report = json.loads(json_text)

    assert json_text.endswith("\n")
    assert parsed_report == profanity_report