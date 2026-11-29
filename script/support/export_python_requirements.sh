#!/usr/bin/env bash

# Export PyPI requirements for Docker layer caching (pip freeze --exclude-editable).

export_editable_project_requirements() {
  local requirements_filepath="$1"
  local temporary_directory_path

  if [[ -z "${requirements_filepath}" ]]; then
    echo "error: requirements filepath is required" >&2
    return 1
  fi

  temporary_directory_path="$(mktemp -d)"

  if ! python -m venv "${temporary_directory_path}"; then
    echo "error: failed to create temporary venv at ${temporary_directory_path}" >&2
    rm -rf "${temporary_directory_path}"
    return 1
  fi

  "${temporary_directory_path}/bin/python" -m pip install -q pip setuptools wheel
  "${temporary_directory_path}/bin/python" -m pip install -q -e ".[profanity]"
  "${temporary_directory_path}/bin/pip" freeze --exclude-editable > "${requirements_filepath}"
  rm -rf "${temporary_directory_path}"
}
