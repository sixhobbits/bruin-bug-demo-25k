#!/bin/bash
# Usage: ./run.sh /path/to/bruin
# Runs the one-asset pipeline with the given bruin binary into a fresh
# repro.duckdb, then verifies row integrity.
set -eu
cd "$(dirname "$0")"
BRUIN="${1:?usage: ./run.sh /path/to/bruin}"

rm -f repro.duckdb
"$BRUIN" version | head -1
"$BRUIN" run --workers 1 --config-file "$PWD/.bruin.yml" pipeline/ | tail -3
uv run --with duckdb python3 verify.py
