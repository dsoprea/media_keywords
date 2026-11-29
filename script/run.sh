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

CONTAINER_FLAGS=("$@")

if ! docker run --rm \
  "${DOCKER_ARGUMENTS[@]}" \
  "${IMAGE_TAG}" \
  "${SUBCOMMAND}" \
  "$SRT_FILEPATH" \
  "${CONTAINER_FLAGS[@]}"; then
  die "docker run failed image_tag=${IMAGE_TAG}"
fi
