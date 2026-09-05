"""Embed reference_vocabularies/*/tags_descriptive.txt into config modules."""

import argparse
import os
import sys


REFERENCE_VOCABULARY_CONFIG_SPECS = (
    {
        "tags_source": "harvard_general_inquirer",
        "subdirectory_name": "harvard_general_inquirer",
        "constant_name": "HARVARD_GENERAL_INQUIRER_TAGS",
        "module_docstring": (
            "Harvard General Inquirer dictionary entry words "
            "(reference_vocabularies/harvard_general_inquirer/tags_descriptive.txt)."),
    },
    {
        "tags_source": "open_images",
        "subdirectory_name": "open_images",
        "constant_name": "OPEN_IMAGES_TAGS",
        "module_docstring": (
            "Open Images v6 class names "
            "(reference_vocabularies/open_images/tags_descriptive.txt)."),
    },
    {
        "tags_source": "schema_org",
        "subdirectory_name": "schema_org",
        "constant_name": "SCHEMA_ORG_TAGS",
        "module_docstring": (
            "Schema.org graph term local names "
            "(reference_vocabularies/schema_org/tags_descriptive.txt)."),
    },
    {
        "tags_source": "unesco",
        "subdirectory_name": "unesco",
        "constant_name": "UNESCO_TAGS",
        "module_docstring": (
            "UNESCO Thesaurus English prefLabels "
            "(reference_vocabularies/unesco/tags_descriptive.txt)."),
    },
)


def build_argument_parser():
    """Build argparse for embed_reference_vocabulary_tags."""

    parser = argparse.ArgumentParser(
        description=(
            "Write embedded reference vocabulary tag tuples under "
            "src/movie_keywords/config/ from reference_vocabularies/*/tags_descriptive.txt"))
    parser.add_argument(
        "repository_root",
        help="Repository root containing reference_vocabularies/ and src/")
    return parser


def load_tag_labels_from_tags_descriptive_txt(tags_descriptive_txt_filepath):
    """Return tag labels read from a tags_descriptive.txt file."""

    tag_labels = []

    with open(tags_descriptive_txt_filepath, encoding="utf-8") as tags_descriptive_txt_handle:
        for tags_descriptive_txt_line in tags_descriptive_txt_handle:
            tag_label = tags_descriptive_txt_line.rstrip("\n")

            if tag_label == "":
                continue

            tag_labels.append(tag_label)

    return tag_labels


def build_config_module_text(constant_name, module_docstring, tag_labels):
    """Return Python source for one embedded tags config module."""

    module_lines = [
        '"""{module_docstring}"""'.format(
            module_docstring=module_docstring),
        "",
        "{constant_name} = (".format(
            constant_name=constant_name),
    ]

    for tag_label in tag_labels:
        module_lines.append("    {tag_label!r},".format(
            tag_label=tag_label))

    module_lines.append(")")
    module_lines.append("")

    return "\n".join(module_lines)


def write_embedded_reference_vocabulary_config_modules(
        repository_root,
        reference_vocabulary_config_specs):
    """Write one config module per reference vocabulary tags_descriptive.txt."""

    reference_vocabularies_directory_path = os.path.join(
        repository_root,
        "reference_vocabularies")
    config_directory_path = os.path.join(
        repository_root,
        "src",
        "movie_keywords",
        "config")

    for reference_vocabulary_config_spec in reference_vocabulary_config_specs:
        tags_descriptive_txt_filepath = os.path.join(
            reference_vocabularies_directory_path,
            reference_vocabulary_config_spec["subdirectory_name"],
            "tags_descriptive.txt")

        if not os.path.isfile(tags_descriptive_txt_filepath):
            message = "missing descriptive tags file: {tags_descriptive_txt_filepath}".format(
                tags_descriptive_txt_filepath=tags_descriptive_txt_filepath)
            raise FileNotFoundError(message)

        tag_labels = load_tag_labels_from_tags_descriptive_txt(
            tags_descriptive_txt_filepath)
        config_module_text = build_config_module_text(
            reference_vocabulary_config_spec["constant_name"],
            reference_vocabulary_config_spec["module_docstring"],
            tag_labels)
        config_module_filename = "{tags_source}_tags.py".format(
            tags_source=reference_vocabulary_config_spec["tags_source"])
        config_module_filepath = os.path.join(
            config_directory_path,
            config_module_filename)

        with open(config_module_filepath, "w", encoding="utf-8") as config_module_handle:
            config_module_handle.write(config_module_text)


def main(argv=None):
    """Embed reference vocabulary tag lists into config modules."""

    parser = build_argument_parser()
    if argv is None:
        arguments = parser.parse_args()
    else:
        arguments = parser.parse_args(argv)

    write_embedded_reference_vocabulary_config_modules(
        arguments.repository_root,
        REFERENCE_VOCABULARY_CONFIG_SPECS)

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
