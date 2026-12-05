#!/bin/sh
# The full test suite, in the project's own environment.
cd "$(dirname "$0")/.." || exit 1
exec uv run python -m pytest -q tests "$@"
