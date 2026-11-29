import media_keywords.subtitle_assess_report


def test_build_assess_report_shape_and_audience_adults_for_action_fixture():
    """Assess report exposes assessment + metadata and adults for violent keywords fixture."""

    cue_records = [
        {
            "cue_number": 1,
            "start_second_absolute": 0.0,
            "stop_second_absolute": 5.0,
            "text": "Kill murder gun shoot violence everywhere.",
        },
        {
            "cue_number": 2,
            "start_second_absolute": 10.0,
            "stop_second_absolute": 15.0,
            "text": "Fuck this shit.",
        },
    ]
    keywords_record = {
        "tags": ["action", "thriller", "crime", "guns", "shootout"],
        "themes": ["revenge"],
        "content_negative": [
            {
                "category": "Violence & Scariness",
                "description": "intense violence.",
                "rating": "high",
            },
        ],
        "content_positive": [],
    }
    profanity_record = {
        "assessment": {"profanity": "high"},
        "instances": [
            {
                "cue_number": 2,
                "start_seconds": 10.0,
                "stop_seconds": 15.0,
                "words": ["fuck", "shit"],
            },
        ],
        "overview": {
            "profanity_tallies": {"fuck": 1, "shit": 1},
            "total_profanity_hit_count": 2,
            "total_word_count": 12,
            "total_subtitle_duration_seconds": 15.0,
            "profanity_cue_count": 1,
            "profanity_hits_per_minute": 8.0,
            "profanity_hits_per_thousand_words": 166.0,
            "unique_profanity_word_count": 2,
            "total_cue_count": 2,
            "first_profanity_start_seconds": 10.0,
            "last_profanity_start_seconds": 10.0,
        },
    }

    assess_report = media_keywords.subtitle_assess_report.build_assess_report(
        cue_records,
        keywords_record,
        profanity_record)

    assert set(assess_report.keys()) == {"assessment", "metadata"}
    assert set(assess_report["assessment"].keys()) == {"derived", "factors"}
    assert assess_report["assessment"]["derived"]["audience"] == "adults"
    assert assess_report["assessment"]["factors"]["profanity"] == "high"
    assert "violence" in assess_report["metadata"]
    assert "readability" in assess_report["metadata"]
    assert "child_audience" in assess_report["metadata"]
    assert "tag_hits" in assess_report["metadata"]
    assert "temporal" in assess_report["metadata"]
    assert assess_report["metadata"]["tag_hits"]["adult_leaning_tag_present"] is True