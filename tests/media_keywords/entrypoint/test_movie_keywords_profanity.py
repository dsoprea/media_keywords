import io
from unittest import mock

import media_keywords.entrypoint.profanity


@mock.patch("media_keywords.entrypoint.profanity.sys.stdout.flush")
@mock.patch("media_keywords.entrypoint.profanity.sys.stdout", new_callable=io.StringIO)
@mock.patch("media_keywords.subtitle_profanity.format_profanity_report_json")
@mock.patch("media_keywords.subtitle_profanity.build_profanity_report")
@mock.patch("media_keywords.subtitle_profanity.scan_profanity_from_cue_records")
@mock.patch("media_keywords.srt_cue.load_srt_cue_records_from_filepath")
def test_profanity_main_writes_json_report_to_stdout(
        mock_load_srt_cue_records_from_filepath,
        mock_scan_profanity_from_cue_records,
        mock_build_profanity_report,
        mock_format_profanity_report_json,
        mock_stdout,
        mock_stdout_flush):
    """profanity subcommand writes one JSON report to stdout by default."""

    cue_records = [{"text": "What the damn hell."}]
    word_counts_by_profanity_word = {
        "damn": 1,
        "hell": 1,
    }
    profanity_cue_records = [{
        "cue_number": 1,
        "start_seconds": 1.0,
        "stop_seconds": 2.0,
        "words": ["damn", "hell"],
    }]
    profanity_report = {
        "assessment": {"profanity": "low-medium"},
        "instances": profanity_cue_records,
        "overview": {"profanity_tallies": word_counts_by_profanity_word},
    }
    mock_load_srt_cue_records_from_filepath.return_value = cue_records
    mock_scan_profanity_from_cue_records.return_value = (
        word_counts_by_profanity_word,
        profanity_cue_records,
    )
    mock_build_profanity_report.return_value = profanity_report
    mock_format_profanity_report_json.return_value = (
        '{"instances": [], "overview": {}}\n')

    exit_code = media_keywords.entrypoint.profanity.main([
        "/path/to/scrubbed.srt",
    ])

    assert exit_code == 0
    mock_load_srt_cue_records_from_filepath.assert_called_once_with(
        "/path/to/scrubbed.srt")
    mock_scan_profanity_from_cue_records.assert_called_once_with(
        cue_records,
        show_progress=True)
    mock_build_profanity_report.assert_called_once_with(
        word_counts_by_profanity_word,
        profanity_cue_records,
        cue_records)
    mock_format_profanity_report_json.assert_called_once_with(
        profanity_report)
    assert mock_stdout.getvalue() == '{"instances": [], "overview": {}}\n'
    mock_stdout_flush.assert_called_once()


@mock.patch("media_keywords.entrypoint.profanity.sys.stdout.flush")
@mock.patch("media_keywords.entrypoint.profanity.sys.stdout", new_callable=io.StringIO)
@mock.patch("media_keywords.subtitle_profanity.format_profanity_report_json")
@mock.patch("media_keywords.subtitle_profanity.build_profanity_report")
@mock.patch("media_keywords.subtitle_profanity.scan_profanity_from_cue_records")
@mock.patch("media_keywords.srt_cue.load_srt_cue_records_from_filepath")
def test_profanity_main_writes_report_when_no_profanity_found(
        mock_load_srt_cue_records_from_filepath,
        mock_scan_profanity_from_cue_records,
        mock_build_profanity_report,
        mock_format_profanity_report_json,
        mock_stdout,
        mock_stdout_flush):
    """profanity subcommand still writes a full JSON report when no profanity is found."""

    cue_records = [{"text": "Hello there."}]
    profanity_report = {
        "assessment": {"profanity": "low"},
        "instances": [],
        "overview": {"profanity_tallies": {}},
    }
    mock_load_srt_cue_records_from_filepath.return_value = cue_records
    mock_scan_profanity_from_cue_records.return_value = ({}, [])
    mock_build_profanity_report.return_value = profanity_report
    mock_format_profanity_report_json.return_value = (
        '{"instances": [], "overview": {"profanity_tallies": {}}}\n')

    exit_code = media_keywords.entrypoint.profanity.main([
        "/path/to/scrubbed.srt",
    ])

    assert exit_code == 0
    mock_build_profanity_report.assert_called_once_with(
        {},
        [],
        cue_records)
    mock_format_profanity_report_json.assert_called_once_with(
        profanity_report)
    assert mock_stdout.getvalue() == (
        '{"instances": [], "overview": {"profanity_tallies": {}}}\n')
    mock_stdout_flush.assert_called_once()


@mock.patch("media_keywords.entrypoint.profanity.sys.stdout.flush")
@mock.patch("media_keywords.entrypoint.profanity.sys.stdout", new_callable=io.StringIO)
@mock.patch("media_keywords.subtitle_profanity.format_profanity_cue_records_table")
@mock.patch("media_keywords.subtitle_profanity.scan_profanity_from_cue_records")
@mock.patch("media_keywords.srt_cue.load_srt_cue_records_from_filepath")
def test_profanity_main_writes_table_when_table_flag_set(
        mock_load_srt_cue_records_from_filepath,
        mock_scan_profanity_from_cue_records,
        mock_format_profanity_cue_records_table,
        mock_stdout,
        mock_stdout_flush):
    """profanity subcommand writes a sorted offset table when --table is set."""

    cue_records = [{"text": "Damn."}]
    profanity_cue_records = [{
        "cue_number": 1,
        "start_seconds": 1.5,
        "stop_seconds": 2.0,
        "words": ["damn"],
    }]
    mock_load_srt_cue_records_from_filepath.return_value = cue_records
    mock_scan_profanity_from_cue_records.return_value = (
        {"damn": 1},
        profanity_cue_records,
    )
    mock_format_profanity_cue_records_table.return_value = (
        "Cue  Time Offset    Stop           Words\n"
        "---  -------------  -------------  -----\n"
        "1    00:00:01.500   00:00:02.000   damn")

    exit_code = media_keywords.entrypoint.profanity.main([
        "/path/to/scrubbed.srt",
        "--table",
    ])

    assert exit_code == 0
    mock_scan_profanity_from_cue_records.assert_called_once_with(
        cue_records,
        show_progress=True)
    mock_format_profanity_cue_records_table.assert_called_once_with(
        profanity_cue_records)
    assert mock_stdout.getvalue() == (
        "Cue  Time Offset    Stop           Words\n"
        "---  -------------  -------------  -----\n"
        "1    00:00:01.500   00:00:02.000   damn\n\n")
    mock_stdout_flush.assert_called_once()