#!/usr/bin/env bash

# Run movie_keywords in Docker; forwards arguments to the container entrypoint.

set -euo pipefail

SCRIPT_DIRECTORY_PATH="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IMAGE_TAG="movie_keywords:latest"

usage_help() {
  echo "Usage: $(basename "$0") [SUBCOMMAND] SRT_FILEPATH [flags...]"
  echo "  SUBCOMMAND    keywords (default) or profanity"
  echo "  -h, --help    Show this help"
  echo ""
  echo "Keywords: requires GEMINI_API_SECRET; runs movie_keywords keywords SRT_FILEPATH …"
  echo "Profanity: runs movie_keywords profanity SRT_FILEPATH …"
  echo "  --output-path HOST_DIR bind-mounts the directory for profanity.jsonl output."
  echo ""
  echo "Build the image with: ${SCRIPT_DIRECTORY_PATH}/build.sh"
  echo "Bind-mounts SRT_FILEPATH read-only at the same absolute path inside the container."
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
if [[ "$1" == "keywords" || "$1" == "profanity" ]]; then
  SUBCOMMAND="$1"
  shift
fi

if [[ $# -lt 1 ]]; then
  die "usage: $(basename "$0") [keywords|profanity] SRT_FILEPATH [flags...]"
fi

SRT_FILEPATH="$(readlink -f "$1")"
shift

DOCKER_ARGUMENTS=(-v "${SRT_FILEPATH}:${SRT_FILEPATH}:ro")

if [[ "$SUBCOMMAND" == "keywords" ]]; then
  if [[ -n "${GEMINI_API_SECRET:-}" ]]; then
    DOCKER_ARGUMENTS+=(-e "GEMINI_API_SECRET=${GEMINI_API_SECRET}")
  else
    die "GEMINI_API_SECRET is not set"
  fi
fi

CONTAINER_FLAGS=()

if [[ "$SUBCOMMAND" == "profanity" ]]; then
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --output-path)
        if [[ $# -lt 2 ]]; then
          die "--output-path requires a value"
        fi
        mkdir -p "$2"
        OUTPUT_DIRECTORY_PATH="$(readlink -f "$2")"
        shift 2
        DOCKER_ARGUMENTS+=(-v "${OUTPUT_DIRECTORY_PATH}:${OUTPUT_DIRECTORY_PATH}")
        CONTAINER_FLAGS+=(--output-path "${OUTPUT_DIRECTORY_PATH}")
        ;;
      *)
        CONTAINER_FLAGS+=("$1")
        shift
        ;;
    esac
  done
else
  CONTAINER_FLAGS=("$@")
fi

if ! docker run --rm \
  "${DOCKER_ARGUMENTS[@]}" \
  "${IMAGE_TAG}" \
  "${SUBCOMMAND}" \
  "$SRT_FILEPATH" \
  "${CONTAINER_FLAGS[@]}"; then
  die "docker run failed image_tag=${IMAGE_TAG}"
fi

if [[ "$SUBCOMMAND" == "profanity" ]] && [[ -n "${OUTPUT_DIRECTORY_PATH:-}" ]]; then
  echo "wrote ${OUTPUT_DIRECTORY_PATH}/profanity.jsonl" >&2
fi