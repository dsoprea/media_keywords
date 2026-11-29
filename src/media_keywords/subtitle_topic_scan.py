import re

import media_keywords.subtitle_profanity

_WORD_TOKEN_PATTERN = re.compile(r"[\w']+")


def tokenize_cue_text(text):
    """Return word tokens from subtitle text."""

    return _WORD_TOKEN_PATTERN.findall(text)


def scan_topic_lexicon_from_cue_records(cue_records, lexicon_tokens):
    """Scan cues for lexicon token hits; return tallies and per-cue hit records."""

    lexicon_lookup = {token.lower(): token for token in lexicon_tokens}
    word_counts_by_token = {}
    topic_cue_records = []

    for cue_record in cue_records:
        tokens_hits_in_cue = []

        for token_text in tokenize_cue_text(cue_record["text"]):
            normalized_token = token_text.lower()
            if normalized_token not in lexicon_lookup:
                continue

            canonical_token = lexicon_lookup[normalized_token]
            tokens_hits_in_cue.append(canonical_token)
            try:
                word_counts_by_token[canonical_token] = \
                    word_counts_by_token[canonical_token] + 1
            except KeyError:
                word_counts_by_token[canonical_token] = 1

        if len(tokens_hits_in_cue) > 0:
            unique_tokens = sorted(set(tokens_hits_in_cue))
            topic_cue_records.append({
                "cue_number": cue_record["cue_number"],
                "start_seconds": cue_record["start_second_absolute"],
                "stop_seconds": cue_record["stop_second_absolute"],
                "words": unique_tokens,
            })

    return word_counts_by_token, topic_cue_records


def compute_longest_gap_between_cue_starts_seconds(topic_cue_records):
    """Return longest gap in seconds between consecutive hit cue start times."""

    if len(topic_cue_records) < 2:
        return None

    sorted_cue_records = sorted(
        topic_cue_records,
        key=lambda topic_cue_record: topic_cue_record["start_seconds"])
    start_seconds_list = [
        topic_cue_record["start_seconds"]
        for topic_cue_record in sorted_cue_records]
    longest_gap_seconds = 0.0

    for index in range(1, len(start_seconds_list)):
        gap_seconds = start_seconds_list[index] - start_seconds_list[index - 1]
        if gap_seconds > longest_gap_seconds:
            longest_gap_seconds = gap_seconds

    return longest_gap_seconds


def compute_fraction_of_duration_with_hit_cues(
        topic_cue_records,
        total_subtitle_duration_seconds):
    """Return fraction of subtitle span covered by hit cue intervals (merged)."""

    if total_subtitle_duration_seconds <= 0.0 or len(topic_cue_records) == 0:
        return 0.0

    sorted_cue_records = sorted(
        topic_cue_records,
        key=lambda topic_cue_record: topic_cue_record["start_seconds"])
    merged_intervals = []

    for topic_cue_record in sorted_cue_records:
        start_seconds = topic_cue_record["start_seconds"]
        stop_seconds = topic_cue_record["stop_seconds"]
        if len(merged_intervals) == 0:
            merged_intervals.append([start_seconds, stop_seconds])
            continue

        last_start_seconds, last_stop_seconds = merged_intervals[-1]
        if start_seconds <= last_stop_seconds:
            if stop_seconds > last_stop_seconds:
                merged_intervals[-1][1] = stop_seconds
        else:
            merged_intervals.append([start_seconds, stop_seconds])

    covered_seconds = 0.0

    for start_seconds, stop_seconds in merged_intervals:
        covered_seconds = covered_seconds + (stop_seconds - start_seconds)

    return covered_seconds / total_subtitle_duration_seconds


def build_topic_overview(cue_records, word_counts_by_token, topic_cue_records):
    """Return overview statistics for one topic category from scan results."""

    span_statistics = \
        media_keywords.subtitle_profanity.build_subtitle_span_statistics_from_cue_records(
            cue_records)
    total_word_count = span_statistics["total_word_count"]
    total_subtitle_duration_seconds = span_statistics["total_subtitle_duration_seconds"]
    tallies = dict(word_counts_by_token)
    topic_cue_count = len(topic_cue_records)
    total_hit_count = 0

    for hit_count in tallies.values():
        total_hit_count = total_hit_count + hit_count

    unique_word_count = len(tallies)

    if total_word_count > 0:
        hits_per_thousand_words = 1000.0 * total_hit_count / total_word_count
    else:
        hits_per_thousand_words = 0.0

    if total_subtitle_duration_seconds > 0.0:
        hits_per_minute = total_hit_count / (total_subtitle_duration_seconds / 60.0)
    else:
        hits_per_minute = 0.0

    overview = {
        "first_hit_start_seconds": None,
        "fraction_of_subtitle_duration_with_hits": \
            compute_fraction_of_duration_with_hit_cues(
                topic_cue_records,
                total_subtitle_duration_seconds),
        "hits_per_minute": hits_per_minute,
        "hits_per_thousand_words": hits_per_thousand_words,
        "last_hit_start_seconds": None,
        "longest_gap_between_hit_cues_seconds": \
            compute_longest_gap_between_cue_starts_seconds(topic_cue_records),
        "tallies": tallies,
        "topic_cue_count": topic_cue_count,
        "total_hit_count": total_hit_count,
        "total_subtitle_duration_seconds": total_subtitle_duration_seconds,
        "total_word_count": total_word_count,
        "unique_word_count": unique_word_count,
    }

    if topic_cue_count > 0:
        start_seconds_list = [
            topic_cue_record["start_seconds"]
            for topic_cue_record in topic_cue_records]
        overview["first_hit_start_seconds"] = min(start_seconds_list)
        overview["last_hit_start_seconds"] = max(start_seconds_list)

    return overview