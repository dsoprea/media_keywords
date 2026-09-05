"""Extract simple tag lists from reference vocabulary downloads."""

import csv
import gzip
import io
import json
import os
import re
import sys
import zipfile


_SCRIPT_SUPPORT_DIRECTORY_PATH = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_SUPPORT_DIRECTORY_PATH not in sys.path:
    sys.path.insert(0, _SCRIPT_SUPPORT_DIRECTORY_PATH)

import reference_vocabulary_descriptive_tags


TAGS_TXT_FILENAME = "tags.txt"
UNESCO_ENGLISH_PREF_LABEL_ON_PREF_LABEL_LINE_PATTERN = re.compile(
    r"\"([^\"]+)\"@en")


def write_tags_txt(tags_txt_filepath, tag_labels):
    """Write sorted unique tag labels, one per line."""

    sorted_tag_labels = sorted(set(tag_labels))

    with open(tags_txt_filepath, "w", encoding="utf-8") as tags_txt_handle:
        for tag_label in sorted_tag_labels:
            tags_txt_handle.write("{tag_label}\n".format(
                tag_label=tag_label))


def extract_open_images_tags(reference_vocabularies_directory_path):
    """Write Open Images class names to tags.txt."""

    open_images_directory_path = os.path.join(
        reference_vocabularies_directory_path,
        "open_images")
    class_descriptions_csv_filepath = os.path.join(
        open_images_directory_path,
        "oidv6-class-descriptions.csv")
    tags_txt_filepath = os.path.join(
        open_images_directory_path,
        TAGS_TXT_FILENAME)

    if not os.path.isfile(class_descriptions_csv_filepath):
        return

    class_names = []

    with open(class_descriptions_csv_filepath, newline="", encoding="utf-8") as csv_handle:
        csv_reader = csv.reader(csv_handle)

        for row_index, csv_row in enumerate(csv_reader):
            if row_index == 0:
                continue

            if len(csv_row) < 2:
                continue

            class_names.append(csv_row[1])

    write_tags_txt(tags_txt_filepath, class_names)


def extract_iptc_media_topic_tags(reference_vocabularies_directory_path):
    """Write IPTC Media Topic English labels to tags.txt."""

    iptc_directory_path = os.path.join(
        reference_vocabularies_directory_path,
        "iptc_media_topics")
    mediatopic_json_filepath = os.path.join(
        iptc_directory_path,
        "mediatopic.json")
    tags_txt_filepath = os.path.join(
        iptc_directory_path,
        TAGS_TXT_FILENAME)

    if not os.path.isfile(mediatopic_json_filepath):
        return

    with open(mediatopic_json_filepath, encoding="utf-8") as mediatopic_json_handle:
        mediatopic_data = json.load(mediatopic_json_handle)

    topic_labels = []

    for concept_record in mediatopic_data["conceptSet"]:
        pref_label_record = concept_record["prefLabel"]
        english_label = pref_label_record["en-GB"]
        topic_labels.append(english_label)

    write_tags_txt(tags_txt_filepath, topic_labels)


def extract_schema_org_tags(reference_vocabularies_directory_path):
    """Write Schema.org graph term local names to tags.txt."""

    schema_org_directory_path = os.path.join(
        reference_vocabularies_directory_path,
        "schema_org")
    schema_org_jsonld_filepath = os.path.join(
        schema_org_directory_path,
        "schemaorg-current-https.jsonld")
    tags_txt_filepath = os.path.join(
        schema_org_directory_path,
        TAGS_TXT_FILENAME)

    if not os.path.isfile(schema_org_jsonld_filepath):
        return

    with open(schema_org_jsonld_filepath, encoding="utf-8") as schema_org_jsonld_handle:
        schema_org_data = json.load(schema_org_jsonld_handle)

    schema_org_term_labels = []

    for graph_record in schema_org_data["@graph"]:
        term_identifier = graph_record["@id"]

        if term_identifier.startswith("http://") \
                or term_identifier.startswith("https://"):
            term_local_name = term_identifier.rsplit("/", 1)[-1]
        else:
            term_local_name = term_identifier.split(":", 1)[-1]

        schema_org_term_labels.append(term_local_name)

    write_tags_txt(tags_txt_filepath, schema_org_term_labels)


def extract_unesco_tags(reference_vocabularies_directory_path):
    """Write UNESCO Thesaurus English prefLabels to tags.txt."""

    unesco_directory_path = os.path.join(
        reference_vocabularies_directory_path,
        "unesco")
    unesco_turtle_filepath = os.path.join(
        unesco_directory_path,
        "unesco-thesaurus.ttl")
    tags_txt_filepath = os.path.join(
        unesco_directory_path,
        TAGS_TXT_FILENAME)

    if not os.path.isfile(unesco_turtle_filepath):
        return

    english_pref_labels = []

    with open(unesco_turtle_filepath, encoding="utf-8") as unesco_turtle_handle:
        for turtle_line in unesco_turtle_handle:
            if "skos:prefLabel" not in turtle_line:
                continue

            for pref_label_match in UNESCO_ENGLISH_PREF_LABEL_ON_PREF_LABEL_LINE_PATTERN.finditer(
                    turtle_line):
                english_pref_labels.append(pref_label_match.group(1))

    write_tags_txt(tags_txt_filepath, english_pref_labels)


def extract_harvard_general_inquirer_tags(reference_vocabularies_directory_path):
    """Write Harvard General Inquirer dictionary entry words to tags.txt."""

    harvard_directory_path = os.path.join(
        reference_vocabularies_directory_path,
        "harvard_general_inquirer")
    inqtabs_txt_filepath = os.path.join(
        harvard_directory_path,
        "inqtabs.txt")
    tags_txt_filepath = os.path.join(
        harvard_directory_path,
        TAGS_TXT_FILENAME)

    if not os.path.isfile(inqtabs_txt_filepath):
        return

    dictionary_entry_words = []

    with open(inqtabs_txt_filepath, encoding="utf-8") as inqtabs_txt_handle:
        for row_index, inqtabs_line in enumerate(inqtabs_txt_handle):
            if row_index == 0:
                continue

            inqtabs_fields = inqtabs_line.rstrip("\n").split("\t")

            if len(inqtabs_fields) < 1:
                continue

            dictionary_entry_word = inqtabs_fields[0].strip()

            if dictionary_entry_word == "":
                continue

            dictionary_entry_words.append(dictionary_entry_word)

    write_tags_txt(tags_txt_filepath, dictionary_entry_words)


def extract_coco_tags(reference_vocabularies_directory_path):
    """Write COCO category names to tags.txt."""

    coco_directory_path = os.path.join(
        reference_vocabularies_directory_path,
        "coco")
    annotations_zip_filepath = os.path.join(
        coco_directory_path,
        "annotations_trainval2017.zip")
    tags_txt_filepath = os.path.join(
        coco_directory_path,
        TAGS_TXT_FILENAME)

    if not os.path.isfile(annotations_zip_filepath):
        return

    with open(annotations_zip_filepath, "rb") as annotations_zip_handle:
        annotations_zip_bytes = annotations_zip_handle.read()

    with zipfile.ZipFile(io.BytesIO(annotations_zip_bytes)) as annotations_zip_file:
        with annotations_zip_file.open("annotations/instances_val2017.json") as instances_json_handle:
            instances_data = json.load(instances_json_handle)

    category_names = []

    for category_record in instances_data["categories"]:
        category_names.append(category_record["name"])

    write_tags_txt(tags_txt_filepath, category_names)


def extract_conceptnet_tags(reference_vocabularies_directory_path):
    """Write unique English ConceptNet concept labels to tags.txt."""

    conceptnet_directory_path = os.path.join(
        reference_vocabularies_directory_path,
        "conceptnet")
    assertions_gzip_filepath = os.path.join(
        conceptnet_directory_path,
        "conceptnet-assertions-5.7.0.csv.gz")
    tags_txt_filepath = os.path.join(
        conceptnet_directory_path,
        TAGS_TXT_FILENAME)

    if not os.path.isfile(assertions_gzip_filepath):
        return

    english_concept_labels = set()

    with gzip.open(assertions_gzip_filepath, "rt", encoding="utf-8") as assertions_handle:
        for assertion_line in assertions_handle:
            assertion_fields = assertion_line.rstrip("\n").split("\t")

            if len(assertion_fields) < 4:
                continue

            for concept_uri in assertion_fields[2:4]:
                english_concept_prefix = "/c/en/"

                if not concept_uri.startswith(english_concept_prefix):
                    continue

                concept_label = concept_uri[len(english_concept_prefix):]

                if concept_label.endswith("/"):
                    concept_label = concept_label[:-1]

                if concept_label == "":
                    continue

                english_concept_labels.add(concept_label)

    write_tags_txt(tags_txt_filepath, english_concept_labels)


def main(argv):
    """Extract tags.txt for each reference vocabulary subdirectory."""

    if len(argv) != 2:
        raise SystemExit(
            "usage: extract_reference_vocabulary_review_files.py "
            "<reference_vocabularies_directory_path>")

    reference_vocabularies_directory_path = argv[1]

    extract_open_images_tags(reference_vocabularies_directory_path)
    extract_iptc_media_topic_tags(reference_vocabularies_directory_path)
    extract_schema_org_tags(reference_vocabularies_directory_path)
    extract_unesco_tags(reference_vocabularies_directory_path)
    extract_harvard_general_inquirer_tags(reference_vocabularies_directory_path)
    extract_coco_tags(reference_vocabularies_directory_path)
    extract_conceptnet_tags(reference_vocabularies_directory_path)

    reference_vocabulary_descriptive_tags.write_tags_descriptive_txt_for_all_reference_vocabularies(
        reference_vocabularies_directory_path)


if __name__ == "__main__":
    main(sys.argv)
