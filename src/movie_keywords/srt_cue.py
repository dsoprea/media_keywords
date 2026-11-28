"""Load SubRip cue records from scrubbed SRT files."""

import re

_SRT_TIMESTAMP_PATTERN = re.compile(
    r"^(\d{2}):(\d{2}):(\d{2}),(\d{3}) --> (\d{2}):(\d{2}):(\d{2}),(\d{3})$")


def _parse_srt_timestamp_to_seconds(timestamp_text):
    """Parse one SubRip timestamp to seconds."""

    timestamp_parts = timestamp_text.split(":")
    if len(timestamp_parts) != 3:
        raise ValueError(
            "invalid SRT timestamp: {timestamp_text}".format(
                timestamp_text=timestamp_text))

    hours = int(timestamp_parts[0])
    minutes = int(timestamp_parts[1])
    seconds_text = timestamp_parts[2]
    seconds_parts = seconds_text.split(",")
    seconds = int(seconds_parts[0])
    milliseconds = int(seconds_parts[1])

    return hours * 3600 + minutes * 60 + seconds + milliseconds / 1000.0


def _build_srt_cue_timing_fields(timing_line):
    """Return timing field dict for one SubRip timing line."""

    match = _SRT_TIMESTAMP_PATTERN.match(timing_line)
    if match is None:
        raise ValueError(
            "invalid SRT timing line: {timing_line}".format(
                timing_line=timing_line))

    start_timestamp = "{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}".format(
        hours=int(match.group(1)),
        minutes=int(match.group(2)),
        seconds=int(match.group(3)),
        milliseconds=int(match.group(4)))
    stop_timestamp = "{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}".format(
        hours=int(match.group(5)),
        minutes=int(match.group(6)),
        seconds=int(match.group(7)),
        milliseconds=int(match.group(8)))
    start_second = _parse_srt_timestamp_to_seconds(start_timestamp)
    stop_second = _parse_srt_timestamp_to_seconds(stop_timestamp)

    return {
        "start_second_absolute": start_second,
        "stop_second_absolute": stop_second,
        "start_timestamp": start_timestamp,
        "stop_timestamp": stop_timestamp,
    }


def _line_is_srt_cue_number(line):
    """Return True when line is a SubRip cue index."""

    return line.strip().isdigit()


def _line_is_srt_timing_line(line):
    """Return True when line is a SubRip timing line."""

    return _SRT_TIMESTAMP_PATTERN.match(line) is not None


def _lines_start_new_srt_cue(input_lines, line_index):
    """Return True when input_lines[line_index] begins a new SubRip cue."""

    if line_index + 1 >= len(input_lines):
        return False

    return (
        _line_is_srt_cue_number(input_lines[line_index])
        and _line_is_srt_timing_line(input_lines[line_index + 1]))


def _parse_srt_cue_records(input_lines):
    """Parse SubRip lines into cue records with timing and text lines."""

    cue_records = []
    line_index = 0
    line_count = len(input_lines)

    while line_index < line_count:
        while line_index < line_count and input_lines[line_index].strip() == "":
            line_index = line_index + 1

        if line_index >= line_count:
            break

        if not _lines_start_new_srt_cue(input_lines, line_index):
            line_index = line_index + 1
            continue

        cue_lines = [
            input_lines[line_index],
            input_lines[line_index + 1],
        ]
        line_index = line_index + 2

        while line_index < line_count:
            if input_lines[line_index].strip() == "":
                peek_index = line_index + 1

                while (
                        peek_index < line_count
                        and input_lines[peek_index].strip() == ""):
                    peek_index = peek_index + 1

                if peek_index >= line_count:
                    break

                if _lines_start_new_srt_cue(input_lines, peek_index):
                    break

                cue_lines.append(input_lines[line_index])
                line_index = line_index + 1
                continue

            if _lines_start_new_srt_cue(input_lines, line_index):
                break

            cue_lines.append(input_lines[line_index])
            line_index = line_index + 1

        cue_records.append(cue_lines)

    return cue_records


def load_srt_cue_records_from_filepath(srt_filepath):
    """Return cue dicts with cue number, timing fields, and text from one SRT file."""

    with open(srt_filepath, encoding="utf-8") as handle:
        input_lines = handle.read().splitlines()

    raw_cue_records = _parse_srt_cue_records(input_lines)
    cue_records = []

    for cue_lines in raw_cue_records:
        cue_number = int(cue_lines[0])
        timing_line = cue_lines[1]
        text_lines = cue_lines[2:]
        cue_record = {"cue_number": cue_number}
        cue_record.update(_build_srt_cue_timing_fields(timing_line))
        cue_record["text"] = "\n".join(text_lines)
        cue_records.append(cue_record)

    return cue_records