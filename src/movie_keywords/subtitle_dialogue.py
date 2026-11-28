"""Build contiguous dialogue text from SubRip cue records."""


def build_document_text_from_cue_records(cue_records):
    """Return contiguous dialogue text from all cue records."""

    cue_text_lines = []

    for cue_record in cue_records:
        cue_text_lines.append(cue_record["text"])

    return "\n".join(cue_text_lines)