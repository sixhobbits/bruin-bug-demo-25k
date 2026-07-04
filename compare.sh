#!/bin/bash
# Zero-setup verification: downloads a known-good and a known-bad bruin
# release, runs the same one-asset pipeline with each, and prints both
# verdicts. Requires: curl, uv (https://astral.sh/uv).
set -eu
cd "$(dirname "$0")"

GOOD="${GOOD:-v0.11.587}"   # last release that loads correctly
BAD="${BAD:-v0.11.663}"     # any release >= v0.11.592 reproduces

case "$(uname -s)_$(uname -m)" in
  Darwin_arm64)  ASSET="bruin_Darwin_arm64.tar.gz" ;;
  Darwin_x86_64) ASSET="bruin_Darwin_x86_64.tar.gz" ;;
  Linux_x86_64)  ASSET="bruin_Linux_x86_64.tar.gz" ;;
  Linux_aarch64) ASSET="bruin_Linux_arm64.tar.gz" ;;
  *) echo "unsupported platform $(uname -s) $(uname -m)"; exit 1 ;;
esac

mkdir -p bin
fetch() { # $1 = version tag
  local out="bin/bruin-$1"
  [ -x "$out" ] && return
  echo "downloading bruin $1..."
  curl -sfL "https://github.com/bruin-data/bruin/releases/download/$1/$ASSET" \
    | tar xz -C bin bruin
  mv bin/bruin "$out"
}
fetch "$GOOD"
fetch "$BAD"

echo
for V in "$GOOD" "$BAD"; do
  echo "=== bruin $V ==="
  ./run.sh "bin/bruin-$V" || true
  echo
done