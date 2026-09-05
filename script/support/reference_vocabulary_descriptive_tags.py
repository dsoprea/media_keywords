"""Filter reference vocabulary tag lists to descriptive labels."""

import argparse
import csv
import os
import sys


_REPOSITORY_ROOT = os.path.abspath(os.path.join(
    os.path.dirname(__file__),
    "..",
    ".."))
_SRC_DIRECTORY_PATH = os.path.join(
    _REPOSITORY_ROOT,
    "src")
if _SRC_DIRECTORY_PATH not in sys.path:
    sys.path.insert(0, _SRC_DIRECTORY_PATH)

import movie_keywords.plot_tags


TAGS_TXT_FILENAME = "tags.txt"
TAGS_DESCRIPTIVE_TXT_FILENAME = "tags_descriptive.txt"

HARVARD_DESCRIPTIVE_OTHTAGS_FIRST_TOKENS = frozenset((
    "Modif",
    "Noun",
    "NOUN",
))

SCHEMA_ORG_NON_DESCRIPTIVE_SUFFIXES = (
    "Action",
)


def build_argument_parser():
    """Build argparse for reference_vocabulary_descriptive_tags."""

    parser = argparse.ArgumentParser(
        description=(
            "Write reference_vocabularies/*/tags_descriptive.txt from tags.txt "
            "or Harvard inqtabs.txt POS metadata."))
    parser.add_argument(
        "reference_vocabularies_directory_path",
        help="Directory containing reference vocabulary subdirectories")
    return parser


def load_tag_labels_from_tags_txt(tags_txt_filepath):
    """Return tag labels read from a tags.txt file."""

    tag_labels = []

    with open(tags_txt_filepath, encoding="utf-8") as tags_txt_handle:
        for tags_txt_line in tags_txt_handle:
            tag_label = tags_txt_line.rstrip("\n")

            if tag_label == "":
                continue

            tag_labels.append(tag_label)

    return tag_labels


def write_tags_descriptive_txt(tags_descriptive_txt_filepath, tag_labels):
    """Write sorted unique distilled descriptive tag labels, one per line."""

    distilled_tag_labels = []

    for tag_label in tag_labels:
        distilled_tag_label = movie_keywords.plot_tags.distill_plot_tag_text(tag_label)

        if distilled_tag_label == "":
            continue

        distilled_tag_labels.append(distilled_tag_label)

    sorted_tag_labels = sorted(set(distilled_tag_labels))

    with open(tags_descriptive_txt_filepath, "w", encoding="utf-8") as tags_descriptive_txt_handle:
        for tag_label in sorted_tag_labels:
            tags_descriptive_txt_handle.write("{tag_label}\n".format(
                tag_label=tag_label))


def filter_harvard_general_inquirer_descriptive_tag_labels(inqtabs_txt_filepath):
    """Return Harvard Inquirer entries whose Othtags are noun or modifier."""

    descriptive_tag_labels = []

    with open(inqtabs_txt_filepath, encoding="utf-8") as inqtabs_txt_handle:
        inqtabs_csv_reader = csv.DictReader(inqtabs_txt_handle, delimiter="\t")

        for inqtabs_row in inqtabs_csv_reader:
            dictionary_entry_word = inqtabs_row["Entry"].strip()

            if dictionary_entry_word == "":
                continue

            othtags_text = inqtabs_row["Othtags"].strip()

            if othtags_text == "":
                continue

            othtags_first_token = othtags_text.split()[0]

            if othtags_first_token not in HARVARD_DESCRIPTIVE_OTHTAGS_FIRST_TOKENS:
                continue

            descriptive_tag_labels.append(dictionary_entry_word)

    return descriptive_tag_labels


def filter_schema_org_descriptive_tag_labels(tag_labels):
    """Return Schema.org terms that are not verb-shaped Action types."""

    descriptive_tag_labels = []

    for tag_label in tag_labels:
        if _schema_org_tag_label_is_non_descriptive(tag_label):
            continue

        descriptive_tag_labels.append(tag_label)

    return descriptive_tag_labels


def _schema_org_tag_label_is_non_descriptive(tag_label):
    """Return True when tag_label is a Schema.org Action-style verb term."""

    for non_descriptive_suffix in SCHEMA_ORG_NON_DESCRIPTIVE_SUFFIXES:
        if tag_label.endswith(non_descriptive_suffix):
            return True

    return False


def write_tags_descriptive_txt_for_subdirectory(
        reference_vocabularies_directory_path,
        subdirectory_name):
    """Write tags_descriptive.txt for one reference vocabulary subdirectory."""

    subdirectory_path = os.path.join(
        reference_vocabularies_directory_path,
        subdirectory_name)
    tags_txt_filepath = os.path.join(
        subdirectory_path,
        TAGS_TXT_FILENAME)
    tags_descriptive_txt_filepath = os.path.join(
        subdirectory_path,
        TAGS_DESCRIPTIVE_TXT_FILENAME)

    if not os.path.isfile(tags_txt_filepath):
        return

    if subdirectory_name == "harvard_general_inquirer":
        inqtabs_txt_filepath = os.path.join(
            subdirectory_path,
            "inqtabs.txt")

        if not os.path.isfile(inqtabs_txt_filepath):
            message = "missing Harvard inqtabs file: {inqtabs_txt_filepath}".format(
                inqtabs_txt_filepath=inqtabs_txt_filepath)
            raise FileNotFoundError(message)

        descriptive_tag_labels = \
            filter_harvard_general_inquirer_descriptive_tag_labels(
                inqtabs_txt_filepath)
    else:
        tag_labels = load_tag_labels_from_tags_txt(tags_txt_filepath)

        if subdirectory_name == "schema_org":
            descriptive_tag_labels = filter_schema_org_descriptive_tag_labels(
                tag_labels)
        else:
            descriptive_tag_labels = tag_labels

    write_tags_descriptive_txt(
        tags_descriptive_txt_filepath,
        descriptive_tag_labels)


def write_tags_descriptive_txt_for_all_reference_vocabularies(
        reference_vocabularies_directory_path):
    """Write tags_descriptive.txt beside every reference_vocabularies/*/tags.txt."""

    for subdirectory_name in sorted(os.listdir(reference_vocabularies_directory_path)):
        subdirectory_path = os.path.join(
            reference_vocabularies_directory_path,
            subdirectory_name)

        if not os.path.isdir(subdirectory_path):
            continue

        write_tags_descriptive_txt_for_subdirectory(
            reference_vocabularies_directory_path,
            subdirectory_name)


def main(argv=None):
    """Write tags_descriptive.txt for each reference vocabulary subdirectory."""

    parser = build_argument_parser()
    if argv is None:
        arguments = parser.parse_args()
    else:
        arguments = parser.parse_args(argv)

    write_tags_descriptive_txt_for_all_reference_vocabularies(
        arguments.reference_vocabularies_directory_path)

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
