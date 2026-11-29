import media_keywords.config.subtitle_audience_rules
import media_keywords.keywords_llm
import media_keywords.subtitle_dialogue


def count_dialogue_tag_hits_from_cue_records(cue_records):
    """Count case-insensitive tag phrase hits from asset/tags.txt in dialogue text."""

    tags_vocabulary_filepath = media_keywords.keywords_llm.resolve_tags_vocabulary_filepath()
    dialogue_text = media_keywords.subtitle_dialogue.build_document_text_from_cue_records(
        cue_records)
    dialogue_text_lower = dialogue_text.lower()
    dialogue_tallies = {}

    with open(tags_vocabulary_filepath, encoding="utf-8") as handle:
        for line in handle:
            tag_label = line.strip()
            if tag_label == "" or tag_label.startswith("#"):
                continue

            tag_label_lower = tag_label.lower()
            hit_count = dialogue_text_lower.count(tag_label_lower)
            if hit_count > 0:
                dialogue_tallies[tag_label] = hit_count

    return dialogue_tallies


def evaluate_keywords_tag_rules(keywords_record):
    """Return tag_hits rule fields from keywords.tags list."""

    keywords_tags = keywords_record["tags"]
    matched_rules = []
    adult_leaning_tag_present = False
    child_leaning_tag_present = False

    for tag_label in keywords_tags:
        tag_label_lower = tag_label.lower()

        if tag_label_lower in media_keywords.config.subtitle_audience_rules.ADULT_LEANING_TAGS:
            adult_leaning_tag_present = True
            matched_rules.append(
                "adult_leaning_tag:{tag_label}".format(tag_label=tag_label))

        if tag_label_lower in media_keywords.config.subtitle_audience_rules.CHILD_LEANING_TAGS:
            child_leaning_tag_present = True
            matched_rules.append(
                "child_leaning_tag:{tag_label}".format(tag_label=tag_label))

    matched_rules = sorted(matched_rules)

    return {
        "adult_leaning_tag_present": adult_leaning_tag_present,
        "child_leaning_tag_present": child_leaning_tag_present,
        "keywords_tags_matched_rules": matched_rules,
    }