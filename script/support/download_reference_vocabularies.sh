#!/usr/bin/env bash
set -euo pipefail

usage_help() {
  echo "Usage: $(basename "$0") [-h]"
  echo "  Download reference vocabulary files into reference_vocabularies/."
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h | --help)
      usage_help
      exit 0
      ;;
    *)
      echo "error: unknown argument: $1" >&2
      usage_help >&2
      exit 1
      ;;
  esac
done

repository_root="$(cd "$(dirname "$0")/../.." && pwd)"
reference_vocabularies_directory_path="${repository_root}/reference_vocabularies"

mkdir -p \
  "${reference_vocabularies_directory_path}/harvard_general_inquirer" \
  "${reference_vocabularies_directory_path}/iptc_media_topics" \
  "${reference_vocabularies_directory_path}/open_images" \
  "${reference_vocabularies_directory_path}/schema_org" \
  "${reference_vocabularies_directory_path}/unesco"

download_file() {
  local source_url="$1"
  local destination_filepath="$2"

  echo "downloading ${source_url} -> ${destination_filepath}" >&2
  curl --fail --location --silent --show-error \
    --output "${destination_filepath}" \
    "${source_url}"
}

download_file \
  "https://storage.googleapis.com/openimages/v6/oidv6-class-descriptions.csv" \
  "${reference_vocabularies_directory_path}/open_images/oidv6-class-descriptions.csv"

download_file \
  "https://vocabularies.unesco.org/exports/thesaurus/latest/unesco-thesaurus.ttl" \
  "${reference_vocabularies_directory_path}/unesco/unesco-thesaurus.ttl"

download_file \
  "https://schema.org/version/latest/schemaorg-current-https.jsonld" \
  "${reference_vocabularies_directory_path}/schema_org/schemaorg-current-https.jsonld"

download_file \
  "https://cv.iptc.org/newscodes/mediatopic/?format=json" \
  "${reference_vocabularies_directory_path}/iptc_media_topics/mediatopic.json"

download_file \
  "https://inquirer.sites.fas.harvard.edu/inqtabs.txt" \
  "${reference_vocabularies_directory_path}/harvard_general_inquirer/inqtabs.txt"

download_file \
  "https://inquirer.sites.fas.harvard.edu/inqtabs.zip" \
  "${reference_vocabularies_directory_path}/harvard_general_inquirer/inqtabs.zip"

download_file \
  "https://inquirer.sites.fas.harvard.edu/inqdict.txt" \
  "${reference_vocabularies_directory_path}/harvard_general_inquirer/inqdict.txt"

python3 "${repository_root}/script/support/extract_reference_vocabulary_review_files.py" \
  "${reference_vocabularies_directory_path}"

python3 "${repository_root}/script/support/embed_reference_vocabulary_tags.py" \
  "${repository_root}"

echo "reference vocabulary downloads complete: ${reference_vocabularies_directory_path}" >&2
