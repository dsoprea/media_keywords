#!/usr/bin/env bash
set -euo pipefail

script_directory_path="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_directory_path="$(cd "${script_directory_path}/.." && pwd)"

cd "${project_directory_path}"

if [[ -x "${project_directory_path}/.venv/bin/python" ]]; then
  python_executable="${project_directory_path}/.venv/bin/python"
else
  python_executable="python"
fi

"${python_executable}" -m pip install -e ".[dev]" -q
"${python_executable}" -m pytest -q
