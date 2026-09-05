"""Tests for reference vocabulary descriptive tag filtering."""

import csv
import os
import sys


_REPOSITORY_ROOT = os.path.abspath(os.path.join(
    os.path.dirname(__file__),
    "..",
    "..",
    ".."))
_SCRIPT_SUPPORT_DIRECTORY_PATH = os.path.join(
    _REPOSITORY_ROOT,
    "script",
    "support")
sys.path.insert(0, _SCRIPT_SUPPORT_DIRECTORY_PATH)

import reference_vocabulary_descriptive_tags


def test_filter_harvard_general_inquirer_descriptive_tag_labels_keeps_nouns_and_modifiers():
    """Harvard descriptive filter keeps Othtags Noun and Modif entries only."""

    inqtabs_txt_filepath = os.path.join(
        os.path.dirname(__file__),
        "fixtures",
        "harvard_inqtabs_sample.tsv")

    descriptive_tag_labels = \
        reference_vocabulary_descriptive_tags.filter_harvard_general_inquirer_descriptive_tag_labels(
            inqtabs_txt_filepath)

    assert "ABOLITION" in descriptive_tag_labels
    assert "ABLE" in descriptive_tag_labels
    assert "ABANDON" not in descriptive_tag_labels
    assert "INCLUDE" not in descriptive_tag_labels
    assert "APPEAR#1" not in descriptive_tag_labels
    assert "APPEARANCE" in descriptive_tag_labels


def test_write_tags_descriptive_txt_writes_distilled_labels(tmp_path):
    """write_tags_descriptive_txt writes lower-cased single-space distilled labels."""

    tags_descriptive_txt_filepath = os.path.join(str(tmp_path), "tags_descriptive.txt")

    reference_vocabulary_descriptive_tags.write_tags_descriptive_txt(
        tags_descriptive_txt_filepath,
        (
            "GREEK",
            "WASH#3",
            "  spaced   out! ",
        ))

    with open(tags_descriptive_txt_filepath, encoding="utf-8") as tags_descriptive_txt_handle:
        tags_descriptive_text = tags_descriptive_txt_handle.read()

    assert tags_descriptive_text == "greek\nspaced out\nwash 3\n"


def test_filter_schema_org_descriptive_tag_labels_drops_action_terms():
    """Schema.org descriptive filter removes Action-style verb terms."""

    tag_labels = (
        "Movie",
        "AddAction",
        "Person",
        "WatchAction",
    )

    descriptive_tag_labels = \
        reference_vocabulary_descriptive_tags.filter_schema_org_descriptive_tag_labels(
            tag_labels)

    assert descriptive_tag_labels == [
        "Movie",
        "Person",
    ]


def test_write_tags_descriptive_txt_for_subdirectory_harvard(tmp_path):
    """Harvard subdirectory writes tags_descriptive.txt from inqtabs POS metadata."""

    harvard_directory_path = os.path.join(str(tmp_path), "harvard_general_inquirer")
    os.makedirs(harvard_directory_path)
    inqtabs_txt_filepath = os.path.join(harvard_directory_path, "inqtabs.txt")
    tags_txt_filepath = os.path.join(harvard_directory_path, "tags.txt")

    inqtabs_fieldnames = ("Entry", "Othtags")
    inqtabs_rows = (
        {"Entry": "ABANDON", "Othtags": "SUPV"},
        {"Entry": "ABOLITION", "Othtags": "Noun"},
        {"Entry": "ABLE", "Othtags": "Modif"},
    )

    with open(inqtabs_txt_filepath, "w", encoding="utf-8", newline="") as inqtabs_txt_handle:
        inqtabs_csv_writer = csv.DictWriter(
            inqtabs_txt_handle,
            fieldnames=inqtabs_fieldnames,
            delimiter="\t")
        inqtabs_csv_writer.writeheader()

        for inqtabs_row in inqtabs_rows:
            inqtabs_csv_writer.writerow(inqtabs_row)

    with open(tags_txt_filepath, "w", encoding="utf-8") as tags_txt_handle:
        tags_txt_handle.write("ABANDON\nABOLITION\nABLE\n")

    reference_vocabulary_descriptive_tags.write_tags_descriptive_txt_for_subdirectory(
        str(tmp_path),
        "harvard_general_inquirer")

    tags_descriptive_txt_filepath = os.path.join(
        harvard_directory_path,
        "tags_descriptive.txt")

    with open(tags_descriptive_txt_filepath, encoding="utf-8") as tags_descriptive_txt_handle:
        tags_descriptive_text = tags_descriptive_txt_handle.read()

    assert tags_descriptive_text == "able\nabolition\n"
