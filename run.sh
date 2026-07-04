#!/bin/bash
# Usage: ./run.sh /path/to/bruin
# Runs the one-asset pipeline with the given bruin binary into a fresh
# repro.duckdb, then verifies row integrity.
set -eu
cd "$(dirname "$0")"
BRUIN="${1:?usage: ./run.sh /path/to/bruin}"

rm -f repro.duckdb
"$BRUIN" version 2>/dev/null | head -1
"$BRUIN" run --workers 1 --config-file "$PWD/.bruin.yml" pipeline/ > /dev/null
uv run --quiet --with duckdb python3 verify.py
