import re

import media_keywords.subtitle_topic_scan

_VOWEL_PATTERN = re.compile(r"[aeiouy]+", re.IGNORECASE)
_SENTENCE_SPLIT_PATTERN = re.compile(r"[.!?]+")


def count_syllables_in_token(token_text):
    """Return approximate syllable count for one English token."""

    cleaned_token = token_text.lower()
    if cleaned_token == "":
        return 0

    matches = _VOWEL_PATTERN.findall(cleaned_token)
    syllable_count = len(matches)

    if cleaned_token.endswith("e") and syllable_count > 1:
        syllable_count = syllable_count - 1

    if syllable_count < 1:
        syllable_count = 1

    return syllable_count


def build_readability_metadata_from_cue_records(cue_records):
    """Return readability metrics aggregated over all subtitle cues."""

    total_cue_count = len(cue_records)
    total_word_count = 0
    unique_tokens = set()
    total_syllable_count = 0
    sentence_count = 0

    for cue_record in cue_records:
        cue_text = cue_record["text"]
        cue_tokens = media_keywords.subtitle_topic_scan.tokenize_cue_text(cue_text)
        total_word_count = total_word_count + len(cue_tokens)

        for token_text in cue_tokens:
            unique_tokens.add(token_text.lower())
            total_syllable_count = \
                total_syllable_count + count_syllables_in_token(token_text)

        sentence_fragments = [
            fragment.strip()
            for fragment in _SENTENCE_SPLIT_PATTERN.split(cue_text)
            if fragment.strip() != ""]
        if len(sentence_fragments) == 0 and len(cue_tokens) > 0:
            sentence_count = sentence_count + 1
        else:
            sentence_count = sentence_count + len(sentence_fragments)

    if total_cue_count > 0:
        mean_tokens_per_cue = total_word_count / total_cue_count
    else:
        mean_tokens_per_cue = 0.0

    if total_word_count > 0:
        type_token_ratio = len(unique_tokens) / total_word_count
    else:
        type_token_ratio = 0.0

    if sentence_count < 1:
        sentence_count = 1

    if total_word_count > 0:
        flesch_kincaid_grade = (
            0.39 * (total_word_count / sentence_count)
            + 11.8 * (total_syllable_count / total_word_count)
            - 15.59)
    else:
        flesch_kincaid_grade = 0.0

    return {
        "flesch_kincaid_grade": flesch_kincaid_grade,
        "mean_tokens_per_cue": mean_tokens_per_cue,
        "total_cue_count": total_cue_count,
        "total_word_count": total_word_count,
        "type_token_ratio": type_token_ratio,
    }