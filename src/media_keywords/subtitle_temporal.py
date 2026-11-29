import media_keywords.subtitle_topic_scan


def build_profanity_temporal_fields_from_instances(profanity_instances):
    """Return profanity span list and first profanity timestamp from profanity JSON instances."""

    profanity_spans_seconds = []
    first_profanity_seconds = None

    for profanity_instance in profanity_instances:
        start_seconds = profanity_instance["start_seconds"]
        stop_seconds = profanity_instance["stop_seconds"]
        profanity_spans_seconds.append({
            "start_seconds": start_seconds,
            "stop_seconds": stop_seconds,
        })
        if first_profanity_seconds is None or start_seconds < first_profanity_seconds:
            first_profanity_seconds = start_seconds

    profanity_spans_seconds = sorted(
        profanity_spans_seconds,
        key=lambda span_record: span_record["start_seconds"])

    return {
        "first_profanity_seconds": first_profanity_seconds,
        "profanity_spans_seconds": profanity_spans_seconds,
    }


def build_adult_topic_temporal_fields(
        violence_topic_cue_records,
        sexuality_topic_cue_records,
        substances_topic_cue_records,
        total_subtitle_duration_seconds):
    """Return cross-topic temporal metrics for violence, sexuality, and substances hits."""

    combined_topic_cue_records = \
        violence_topic_cue_records + sexuality_topic_cue_records + substances_topic_cue_records

    adult_topic_cue_fraction = \
        media_keywords.subtitle_topic_scan.compute_fraction_of_duration_with_hit_cues(
            combined_topic_cue_records,
            total_subtitle_duration_seconds)
    longest_gap_between_adult_topic_cues_seconds = \
        media_keywords.subtitle_topic_scan.compute_longest_gap_between_cue_starts_seconds(
            combined_topic_cue_records)

    return {
        "adult_topic_cue_fraction": adult_topic_cue_fraction,
        "longest_gap_between_adult_topic_cues_seconds": \
            longest_gap_between_adult_topic_cues_seconds,
    }