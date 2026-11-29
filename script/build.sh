#!/usr/bin/env bash

# Build the media_keywords Docker image.

set -euo pipefail

SCRIPT_DIRECTORY_PATH="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIRECTORY_PATH="$(cd "${SCRIPT_DIRECTORY_PATH}/.." && pwd)"
REQUIREMENTS_DOCKER_FILEPATH="${PROJECT_DIRECTORY_PATH}/requirements.docker.txt"
IMAGE_TAG="media_keywords:latest"

die() {
  echo "error: $*" >&2
  exit 1
}

# shellcheck source=support/export_python_requirements.sh
source "${SCRIPT_DIRECTORY_PATH}/support/export_python_requirements.sh"

cd "${PROJECT_DIRECTORY_PATH}"

export_editable_project_requirements "${REQUIREMENTS_DOCKER_FILEPATH}"

if ! docker build -t "${IMAGE_TAG}" "${PROJECT_DIRECTORY_PATH}"; then
  die "docker build failed image_tag=${IMAGE_TAG}"
fi
