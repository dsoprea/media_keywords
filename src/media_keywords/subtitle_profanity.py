import functools
import json
import re

import better_profanity
import better_profanity.utils
import tabulate

import media_keywords.cli_progress
import media_keywords.subtitle_profanity_assessment


_WORD_TOKEN_PATTERN = re.compile(r"[\w']+")


def _load_profanity_checker():
    """Return a Profanity checker with the default wordlist loaded."""

    profanity_checker = better_profanity.Profanity()
    profanity_checker.load_censor_words()

    return profanity_checker


def _load_canonical_profanity_words(profanity_checker):
    """Return canonical profanity words from the checker default wordlist file."""

    canonical_words = list(
        better_profanity.utils.read_wordlist(
            profanity_checker._default_wordlist_filename))

    return canonical_words


def _tokenize_text(text):
    """Return word tokens from subtitle text."""

    return _WORD_TOKEN_PATTERN.findall(text)


def _resolve_canonical_profanity_word(token_text, profanity_checker):
    """Map one token to its canonical profanity word when the checker recognizes it."""

    normalized_token = token_text.lower()

    for varying_string in profanity_checker.CENSOR_WORDSET:
        if varying_string == normalized_token:
            return str(varying_string)

    return None


def find_profanity_words_in_text(text, profanity_checker, canonical_words):
    """Return canonical profanity words found in text, including repeated hits."""

    _ = canonical_words
    profanity_words_found = []

    for token_text in _tokenize_text(text):
        if not profanity_checker.contains_profanity(token_text):
            continue

        canonical_word = _resolve_canonical_profanity_word(
            token_text,
            profanity_checker)

        if canonical_word is not None:
            profanity_words_found.append(canonical_word)

    return profanity_words_found


@functools.cache
def _get_default_profanity_context():
    """Return the default profanity checker and canonical word list."""

    profanity_checker = _load_profanity_checker()
    canonical_words = _load_canonical_profanity_words(profanity_checker)

    return profanity_checker, canonical_words


def scan_profanity_from_cue_records(cue_records, show_progress=False):
    """Scan cues once; return word counts and per-cue profanity records."""

    profanity_checker, canonical_words = _get_default_profanity_context()
    word_counts_by_profanity_word = {}
    profanity_cue_records = []
    progress_bar = None

    # Progress is optional so unit tests can scan without a stderr bar.
    if show_progress and len(cue_records) > 0:
        progress_bar = media_keywords.cli_progress.StderrProgressBar(len(cue_records))

    try:
        for cue_record in cue_records:
            profanity_words_in_cue = find_profanity_words_in_text(
                cue_record["text"],
                profanity_checker,
                canonical_words)

            for profanity_word in profanity_words_in_cue:
                try:
                    word_counts_by_profanity_word[profanity_word] = \
                        word_counts_by_profanity_word[profanity_word] + 1
                except KeyError:
                    word_counts_by_profanity_word[profanity_word] = 1

            if len(profanity_words_in_cue) > 0:
                unique_profanity_words = sorted(set(profanity_words_in_cue))
                profanity_cue_records.append({
                    "cue_number": cue_record["cue_number"],
                    "start_seconds": cue_record["start_second_absolute"],
                    "stop_seconds": cue_record["stop_second_absolute"],
                    "words": unique_profanity_words,
                })

            if progress_bar is not None:
                progress_bar.advance(
                    "cue {cue_number}".format(
                        cue_number=cue_record["cue_number"]))

    finally:

        if progress_bar is not None:
            progress_bar.finish()

    return word_counts_by_profanity_word, profanity_cue_records


def build_profanity_word_counts_from_cue_records(cue_records, show_progress=False):
    """Return a dict mapping each profane word to its total count across all cues."""

    word_counts_by_profanity_word, _profanity_cue_records = \
        scan_profanity_from_cue_records(
            cue_records,
            show_progress=show_progress)

    return word_counts_by_profanity_word


def build_profanity_cue_records_from_cue_records(cue_records, show_progress=False):
    """Return per-cue profanity records for cues that contain profanity."""

    _word_counts_by_profanity_word, profanity_cue_records = \
        scan_profanity_from_cue_records(
            cue_records,
            show_progress=show_progress)

    return profanity_cue_records


def build_subtitle_span_statistics_from_cue_records(cue_records):
    """Return cue count, token count, and subtitle timeline span in seconds."""

    # Accumulate word tokens and the earliest start / latest stop across cues.
    total_cue_count = len(cue_records)
    total_word_count = 0
    earliest_start_second = None
    latest_stop_second = None

    for cue_record in cue_records:
        cue_tokens = _tokenize_text(cue_record["text"])
        total_word_count = total_word_count + len(cue_tokens)
        start_second = cue_record["start_second_absolute"]
        stop_second = cue_record["stop_second_absolute"]

        if earliest_start_second is None or start_second < earliest_start_second:
            earliest_start_second = start_second

        if latest_stop_second is None or stop_second > latest_stop_second:
            latest_stop_second = stop_second

    if earliest_start_second is None or latest_stop_second is None:
        total_subtitle_duration_seconds = 0.0
    else:
        total_subtitle_duration_seconds = latest_stop_second - earliest_start_second

    return {
        "total_cue_count": total_cue_count,
        "total_subtitle_duration_seconds": total_subtitle_duration_seconds,
        "total_word_count": total_word_count,
    }


def build_profanity_overview(
        cue_records,
        word_counts_by_profanity_word,
        profanity_cue_records):
    """Return overview statistics for profanity ranking from scan results."""

    # Base subtitle span and dialogue volume from the full cue list.
    span_statistics = \
        build_subtitle_span_statistics_from_cue_records(cue_records)
    total_word_count = span_statistics["total_word_count"]
    total_subtitle_duration_seconds = span_statistics["total_subtitle_duration_seconds"]
    profanity_tallies = dict(word_counts_by_profanity_word)
    profanity_cue_count = len(profanity_cue_records)
    total_profanity_hit_count = 0

    for hit_count in profanity_tallies.values():
        total_profanity_hit_count = total_profanity_hit_count + hit_count

    unique_profanity_word_count = len(profanity_tallies)

    # Density metrics for family-friendliness ranking; avoid division by zero.
    if total_word_count > 0:
        profanity_hits_per_thousand_words = \
            1000.0 * total_profanity_hit_count / total_word_count
    else:
        profanity_hits_per_thousand_words = 0.0

    if total_subtitle_duration_seconds > 0.0:
        profanity_hits_per_minute = \
            total_profanity_hit_count / (total_subtitle_duration_seconds / 60.0)
    else:
        profanity_hits_per_minute = 0.0

    overview = {
        "profanity_cue_count": profanity_cue_count,
        "profanity_hits_per_minute": profanity_hits_per_minute,
        "profanity_hits_per_thousand_words": profanity_hits_per_thousand_words,
        "profanity_tallies": profanity_tallies,
        "total_cue_count": span_statistics["total_cue_count"],
        "total_profanity_hit_count": total_profanity_hit_count,
        "total_subtitle_duration_seconds": total_subtitle_duration_seconds,
        "total_word_count": total_word_count,
        "unique_profanity_word_count": unique_profanity_word_count,
    }

    # First and last profanity timestamps support content-review context.
    if profanity_cue_count > 0:
        profanity_start_seconds = [
            profanity_cue_record["start_seconds"]
            for profanity_cue_record in profanity_cue_records]
        overview["first_profanity_start_seconds"] = min(profanity_start_seconds)
        overview["last_profanity_start_seconds"] = max(profanity_start_seconds)
    else:
        overview["first_profanity_start_seconds"] = None
        overview["last_profanity_start_seconds"] = None

    return overview


def build_profanity_report(
        word_counts_by_profanity_word,
        profanity_cue_records,
        cue_records):
    """Return a profanity report dict with overview and sorted instance rows."""

    overview = build_profanity_overview(
        cue_records,
        word_counts_by_profanity_word,
        profanity_cue_records)
    sorted_profanity_cue_records = sorted(
        profanity_cue_records,
        key=lambda profanity_cue_record: profanity_cue_record["start_seconds"])
    assessment = media_keywords.subtitle_profanity_assessment.build_profanity_assessment(
        overview)

    return {
        "assessment": assessment,
        "instances": sorted_profanity_cue_records,
        "overview": overview,
    }


def build_profanity_record_from_cue_records(cue_records, show_progress=False):
    """Scan cues and return one profanity report dict (same shape as profanity stdout)."""

    word_counts_by_profanity_word, profanity_cue_records = \
        scan_profanity_from_cue_records(
            cue_records,
            show_progress=show_progress)
    profanity_report = build_profanity_report(
        word_counts_by_profanity_word,
        profanity_cue_records,
        cue_records)

    return profanity_report


def format_profanity_report_json(profanity_report):
    """Return pretty-printed JSON text for one profanity report dict."""

    json_text = json.dumps(
        profanity_report,
        ensure_ascii=False,
        indent=2,
        sort_keys=True)

    return json_text + "\n"


def format_offset_label(offset_seconds):
    """Return HH:MM:SS.mmm label for one playback offset in seconds."""

    total_milliseconds = int(round(offset_seconds * 1000))
    hours = total_milliseconds // 3600000
    remaining_milliseconds = total_milliseconds - hours * 3600000
    minutes = remaining_milliseconds // 60000
    remaining_milliseconds = remaining_milliseconds - minutes * 60000
    seconds = remaining_milliseconds // 1000
    milliseconds = remaining_milliseconds - seconds * 1000

    return "{hours:02d}:{minutes:02d}:{seconds:02d}.{milliseconds:03d}".format(
        hours=hours,
        minutes=minutes,
        seconds=seconds,
        milliseconds=milliseconds)


def format_profanity_cue_records_table(profanity_cue_records):
    """Return a tabulate table of profanity cues sorted by start offset."""

    # Sort by playback start so earlier cues appear first.
    sorted_profanity_cue_records = sorted(
        profanity_cue_records,
        key=lambda profanity_cue_record: profanity_cue_record["start_seconds"])

    table_rows = []

    for profanity_cue_record in sorted_profanity_cue_records:
        table_rows.append([
            profanity_cue_record["cue_number"],
            format_offset_label(profanity_cue_record["start_seconds"]),
            format_offset_label(profanity_cue_record["stop_seconds"]),
            ", ".join(profanity_cue_record["words"]),
        ])

    return tabulate.tabulate(
        table_rows,
        headers=[
            "Cue",
            "Time Offset",
            "Stop",
            "Words",
        ])