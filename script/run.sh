#!/usr/bin/env bash

# Run media_keywords in Docker; forwards arguments to the container entrypoint.

set -euo pipefail

SCRIPT_DIRECTORY_PATH="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IMAGE_TAG="media_keywords:latest"

usage_help() {
  echo "Usage: $(basename "$0") [SUBCOMMAND] FILES... [flags...]"
  echo "  SUBCOMMAND    keywords (default), profanity, or assess"
  echo "  -h, --help    Show this help"
  echo ""
  echo "Keywords: requires GEMINI_API_SECRET; runs media_keywords keywords SRT_FILEPATH …"
  echo "Profanity: runs media_keywords profanity SRT_FILEPATH …"
  echo "Assess: runs media_keywords assess SRT_FILEPATH KEYWORDS_JSON PROFANITY_JSON"
  echo ""
  echo "Build the image with: ${SCRIPT_DIRECTORY_PATH}/build.sh"
  echo "Bind-mounts input filepaths read-only at the same absolute paths inside the container."
}

die() {
  echo "error: $*" >&2
  exit 1
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h | --help)
      usage_help
      exit 0
      ;;
    *)
      break
      ;;
  esac
done

if [[ $# -lt 1 ]]; then
  usage_help >&2
  exit 1
fi

SUBCOMMAND="keywords"
if [[ "$1" == "keywords" || "$1" == "profanity" || "$1" == "assess" ]]; then
  SUBCOMMAND="$1"
  shift
fi

if [[ "$SUBCOMMAND" == "assess" ]]; then
  if [[ $# -lt 3 ]]; then
    die "usage: $(basename "$0") assess SRT_FILEPATH KEYWORDS_JSON PROFANITY_JSON"
  fi
else
  if [[ $# -lt 1 ]]; then
    die "usage: $(basename "$0") [keywords|profanity] SRT_FILEPATH [flags...]"
  fi
fi

DOCKER_ARGUMENTS=()

if [[ "$SUBCOMMAND" == "assess" ]]; then
  SRT_FILEPATH="$(readlink -f "$1")"
  KEYWORDS_JSON_FILEPATH="$(readlink -f "$2")"
  PROFANITY_JSON_FILEPATH="$(readlink -f "$3")"
  shift 3
  DOCKER_ARGUMENTS+=(
    -v "${SRT_FILEPATH}:${SRT_FILEPATH}:ro"
    -v "${KEYWORDS_JSON_FILEPATH}:${KEYWORDS_JSON_FILEPATH}:ro"
    -v "${PROFANITY_JSON_FILEPATH}:${PROFANITY_JSON_FILEPATH}:ro"
  )
  CONTAINER_POSITIONALS=(
    "$SRT_FILEPATH"
    "$KEYWORDS_JSON_FILEPATH"
    "$PROFANITY_JSON_FILEPATH"
  )
else
  SRT_FILEPATH="$(readlink -f "$1")"
  shift
  DOCKER_ARGUMENTS+=(-v "${SRT_FILEPATH}:${SRT_FILEPATH}:ro")
  CONTAINER_POSITIONALS=("$SRT_FILEPATH")
fi

if [[ "$SUBCOMMAND" == "keywords" ]]; then
  if [[ -n "${GEMINI_API_SECRET:-}" ]]; then
    DOCKER_ARGUMENTS+=(-e "GEMINI_API_SECRET=${GEMINI_API_SECRET}")
  else
    die "GEMINI_API_SECRET is not set"
  fi
fi

CONTAINER_FLAGS=("$@")

if ! docker run --rm \
  "${DOCKER_ARGUMENTS[@]}" \
  "${IMAGE_TAG}" \
  "${SUBCOMMAND}" \
  "${CONTAINER_POSITIONALS[@]}" \
  "${CONTAINER_FLAGS[@]}"; then
  die "docker run failed image_tag=${IMAGE_TAG}"
fi