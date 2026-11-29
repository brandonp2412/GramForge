#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
source lib/config.sh
out="${GRAMFORGE_RELEASE_DIR:-$HOME/.cache/gramforge/releases}"
python3 tools/discover-hushgram.py --out "$out" --download
tmp="$(mktemp .update-state.XXXXXX)"
trap 'rm -f "$tmp"' EXIT
jq -er '"HUSHGRAM_TAG="+.assets.hushgram.tag,"CUSTOM_PATCHES_VERSION="+.assets.custom.tag,"CLI_VERSION="+.assets.cli.tag' "$out/release.json" >"$tmp"
mv -f "$tmp" .update-state
