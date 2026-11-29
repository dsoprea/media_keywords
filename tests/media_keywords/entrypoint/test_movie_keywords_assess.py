import io
import json
import os
import tempfile
from unittest import mock

import media_keywords.entrypoint.media_keywords


@mock.patch("media_keywords.entrypoint.assess.sys.stdout.flush")
@mock.patch("media_keywords.entrypoint.assess.sys.stdout", new_callable=io.StringIO)
@mock.patch("media_keywords.entrypoint.assess.sys.stderr", new_callable=io.StringIO)
@mock.patch("media_keywords.subtitle_assess_report.build_assess_report")
@mock.patch("media_keywords.srt_cue.load_srt_cue_records_from_filepath")
def test_assess_main_writes_assess_json(
        mock_load_srt_cue_records_from_filepath,
        mock_build_assess_report,
        mock_stderr,
        mock_stdout,
        mock_stdout_flush):
    """assess subcommand writes assessment + metadata JSON on stdout."""

    mock_load_srt_cue_records_from_filepath.return_value = [{"text": "Hi."}]
    mock_build_assess_report.return_value = {
        "assessment": {
            "derived": {"audience": "adults"},
            "factors": {
                "profanity": "high",
                "sexuality": "low",
                "substances": "low",
                "violence": "medium-high",
            },
        },
        "metadata": {
            "profanity": {},
        },
    }

    temporary_directory_path = tempfile.mkdtemp()
    keywords_filepath = os.path.join(temporary_directory_path, "keywords.json")
    profanity_filepath = os.path.join(temporary_directory_path, "profanity.json")

    with open(keywords_filepath, "w", encoding="utf-8") as handle:
        json.dump({"tags": ["crime"], "themes": ["x"]}, handle)

    with open(profanity_filepath, "w", encoding="utf-8") as handle:
        json.dump({
            "instances": [],
            "overview": {
                "profanity_tallies": {},
                "total_profanity_hit_count": 0,
            },
        }, handle)

    exit_code = media_keywords.entrypoint.media_keywords.main([
        "assess",
        "/path/to/scrubbed.srt",
        keywords_filepath,
        profanity_filepath,
    ])

    assert exit_code == 0
    parsed_output = json.loads(mock_stdout.getvalue())
    assert parsed_output["assessment"]["derived"]["audience"] == "adults"
    mock_build_assess_report.assert_called_once()
    mock_stdout_flush.assert_called()


@mock.patch("media_keywords.entrypoint.assess.sys.stdout.flush")
@mock.patch("media_keywords.entrypoint.assess.sys.stdout", new_callable=io.StringIO)
@mock.patch("media_keywords.entrypoint.assess.sys.stderr", new_callable=io.StringIO)
@mock.patch("media_keywords.subtitle_assess_report.build_assess_report")
@mock.patch(
    "media_keywords.subtitle_profanity.build_profanity_record_from_cue_records")
@mock.patch(
    "media_keywords.entrypoint.keywords.build_keywords_record_from_cue_records")
@mock.patch("media_keywords.srt_cue.load_srt_cue_records_from_filepath")
def test_assess_null_filepath_generates_keywords_and_profanity_in_memory(
        mock_load_srt_cue_records_from_filepath,
        mock_build_keywords_record_from_cue_records,
        mock_build_profanity_record_from_cue_records,
        mock_build_assess_report,
        mock_stderr,
        mock_stdout,
        mock_stdout_flush):
    """assess with NULL JSON paths generates keywords and profanity in memory."""

    cue_records = [{"text": "Hi."}]
    mock_load_srt_cue_records_from_filepath.return_value = cue_records
    mock_build_keywords_record_from_cue_records.return_value = {
        "tags": ["crime"],
        "themes": ["x"],
    }
    mock_build_profanity_record_from_cue_records.return_value = {
        "instances": [],
        "overview": {
            "profanity_tallies": {},
            "total_profanity_hit_count": 0,
        },
    }
    mock_build_assess_report.return_value = {
        "assessment": {
            "derived": {"audience": "adults"},
            "factors": {
                "profanity": "low",
                "sexuality": "low",
                "substances": "low",
                "violence": "low",
            },
        },
        "metadata": {},
    }

    exit_code = media_keywords.entrypoint.media_keywords.main([
        "assess",
        "/path/to/scrubbed.srt",
        "NULL",
        "NULL",
    ])

    assert exit_code == 0
    mock_build_keywords_record_from_cue_records.assert_called_once_with(
        cue_records)
    mock_build_profanity_record_from_cue_records.assert_called_once_with(
        cue_records,
        show_progress=True)
    mock_build_assess_report.assert_called_once()