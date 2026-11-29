#!/usr/bin/env bash

# Run movie_keywords in Docker; forwards arguments to the container entrypoint.

set -euo pipefail

SCRIPT_DIRECTORY_PATH="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IMAGE_TAG="movie_keywords:latest"

usage_help() {
  echo "Usage: $(basename "$0") SRT_FILEPATH [flags...]"
  echo "  Runs: movie_keywords keywords SRT_FILEPATH [flags...]"
  echo "  -h, --help    Show this help"
  echo ""
  echo "Requires GEMINI_API_SECRET in the environment and a built ${IMAGE_TAG} image."
  echo "Build the image with: ${SCRIPT_DIRECTORY_PATH}/build.sh"
  echo "Bind-mounts SRT_FILEPATH read-only at the same absolute path inside the container."
  echo "Forwards extra flags (for example --imdb-id) after SRT_FILEPATH."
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

SRT_FILEPATH="$(readlink -f "$1")"
shift

DOCKER_ARGUMENTS=(-v "${SRT_FILEPATH}:${SRT_FILEPATH}:ro")

if [[ -n "${GEMINI_API_SECRET:-}" ]]; then
  DOCKER_ARGUMENTS+=(-e "GEMINI_API_SECRET=${GEMINI_API_SECRET}")
else
  die "GEMINI_API_SECRET is not set"
fi

if ! docker run --rm \
  "${DOCKER_ARGUMENTS[@]}" \
  "${IMAGE_TAG}" \
  keywords \
  "$SRT_FILEPATH" \
  "$@"; then
  die "docker run failed image_tag=${IMAGE_TAG}"
fi