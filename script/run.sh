#!/usr/bin/env bash

# Run movie_keywords in Docker; forwards arguments to the container entrypoint.

set -euo pipefail

SCRIPT_DIRECTORY_PATH="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IMAGE_TAG="movie_keywords:latest"

usage_help() {
  echo "Usage: $(basename "$0") [OPTIONS] <tmdb_id>"
  echo "  -h, --help    Show this help"
  echo ""
  echo "Requires TMDB_API_KEY in the environment and a built ${IMAGE_TAG} image."
  echo "Build the image with: ${SCRIPT_DIRECTORY_PATH}/build.sh"
  echo "Forwards remaining arguments to movie_keywords (e.g. --theme-score-threshold 0.12)."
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

if [[ -z "${TMDB_API_KEY:-}" ]]; then
  die "TMDB_API_KEY is not set"
fi

if ! docker run --rm \
  -e "TMDB_API_KEY=${TMDB_API_KEY}" \
  "${IMAGE_TAG}" \
  "$@"; then
  die "docker run failed image_tag=${IMAGE_TAG}"
fi
