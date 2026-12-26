#!/usr/bin/env bash
# Discover verified HushGram releases, build from pinned stock, and promote atomically.
set -euo pipefail
shopt -s inherit_errexit
cd "$(dirname "${BASH_SOURCE[0]}")"
source lib/config.sh
die() { echo "ERROR: $*" >&2; exit 1; }
[[ "${1:-instagram}" == instagram ]] || die "Usage: $0 [instagram]"
mkdir -p apk
exec 9> .gramforge-update.lock
flock 9
export GRAMFORGE_RELEASE_DIR="${GRAMFORGE_RELEASE_DIR:-$HOME/.cache/gramforge/releases}"
# Exit 75 means "not available yet"; cron-update.sh retries it without raising an alarm.
if [[ "${GRAMFORGE_SKIP_UPDATE_CHECK:-false}" != true ]]; then
  status=0
  ./check-instagram-update.sh || status=$?
  [[ "$status" != 75 ]] || exit 75
  [[ "$status" == 0 ]] || die "HushGram release discovery or verification failed."
fi
manifest="$GRAMFORGE_RELEASE_DIR/release.json"
[[ -s "$manifest" ]] || die "Verified release manifest missing."
version="$(jq -er '.target.version' "$manifest")"
[[ "$version" =~ ^[0-9]+([.][0-9]+)+$ ]] || die "Invalid Instagram version in the release manifest."
mapfile -t builds < <(jq -er '.target.builds[]' "$manifest")
[[ "${#builds[@]}" -gt 0 ]] || die "Release manifest has no Instagram build."
for role in hushgram custom cli; do
  name="$(jq -er --arg role "$role" '.assets[$role].name' "$manifest")"
  digest="$(jq -er --arg role "$role" '.assets[$role].sha256' "$manifest")"
  [[ "$name" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ && "$digest" =~ ^[a-f0-9]{64}$ ]] || die "Invalid release asset metadata."
  echo "$digest  $GRAMFORGE_RELEASE_DIR/$role/$name" | sha256sum -c --status || die "Verified asset missing or changed: $role."
done
: "${GRAMFORGE_EXPECTED_SIGNER_SHA256:?Pin the existing production signing certificate}"
[[ "$GRAMFORGE_EXPECTED_SIGNER_SHA256" =~ ^[a-f0-9]{64}$ ]] || die "Invalid signing certificate pin."
hush="$(jq -er '.assets.hushgram.tag' "$manifest")"
custom="$(jq -er '.assets.custom.tag' "$manifest")"
cli="$(jq -er '.assets.cli.tag' "$manifest")"
profile_hash="$({
  jq -cS '{target,assets}' "$manifest"
  sha256sum build-instagram.sh tools/patch-*.py tools/smali_match.py tools/reels_rail.py tools/normalize-apk.py tools/ensure-apktool.sh APKEditor.jar
  find assets/rotta-launcher assets/smali -type f -print0 | sort -z | xargs -0 sha256sum
  printf '%s\n' "$HIDE_HOME" "$HIDE_REELS" "$HIDE_DIRECT" "$HIDE_SEARCH" "$HIDE_PROFILE" "$HIDE_CREATE" "${GRAMFORGE_DEBUG_LOGGING:-false}" "$GRAMFORGE_EXPECTED_SIGNER_SHA256"
} | sha256sum | cut -d' ' -f1)"
profile="hushgram-$hush-custom-$custom-$profile_hash"
output="apk/instagram-patched-$version.apk"
state=".patched-app-state"
get_state() { awk -F= -v k="$1" '$1==k {print substr($0,length(k)+2);exit}' "$state" 2>/dev/null || true; }
if [[ -f "$output" && "$(get_state INSTAGRAM_PATCH_PROFILE)" == "$profile" && "$(get_state INSTAGRAM_APK_SHA256)" == "$(sha256sum "$output" | cut -d' ' -f1)" ]]; then
  echo "instagram: already patched $version ($profile)"
  exit 0
fi
installed="$(get_state INSTAGRAM_VERSION)"
if [[ -n "$installed" && "$installed" != "$version" && "$(printf '%s\n' "$installed" "$version" | sort -V | tail -n 1)" == "$installed" ]]; then
  # Android cannot install an older version without erasing the app's data.
  die "HushGram $hush targets Instagram $version, older than the current $installed."
fi
if [[ -n "${GRAMFORGE_STOCK_XAPK:-}" ]]; then
  stock="$GRAMFORGE_STOCK_XAPK"
  [[ -f "$stock" ]] || die "GRAMFORGE_STOCK_XAPK does not exist: $stock"
else
  build_args=()
  for build in "${builds[@]}"; do build_args+=(--build "$build"); done
  status=0
  stock="$(python3 tools/fetch-stock.py --version "$version" "${build_args[@]}" --cache "$HOME/.cache/gramforge/stock")" || status=$?
  [[ "$status" != 75 ]] || exit 75
  [[ "$status" == 0 ]] || die "Stock Instagram $version could not be fetched and verified."
fi
work="$(mktemp -d "${GRAMFORGE_BUILD_TMPDIR:-$HOME/.cache}/gramforge-build.XXXXXX")"
trap 'rm -rf -- "$work"' EXIT
if ! GRAMFORGE_BUILD_MODE=production ./build-instagram.sh "$stock" "$work"; then
  die "HushGram build failed; current APK and installed-state metadata unchanged."
fi
[[ -s "$work/gramforge.apk" && -s "$work/patch-report.json" ]] || die "Verified builder did not produce the expected outputs."
hash="$(sha256sum "$work/gramforge.apk" | cut -d' ' -f1)"
tmp="$(mktemp apk/.candidate.XXXXXX)"
install -m 0600 "$work/gramforge.apk" "$tmp"
if [[ -f "$output" ]]; then
  oldhash="$(sha256sum "$output" | cut -d' ' -f1)"
  mkdir -p apk/rollback
  [[ -f "apk/rollback/instagram-$version-$oldhash.apk" ]] || install -m 0600 "$output" "apk/rollback/instagram-$version-$oldhash.apk"
fi
mv -f "$tmp" "$output"
install -m 0600 "$work/patch-report.json" "apk/instagram-$version-report.json"
tmp="$(mktemp .patched-app-state.XXXXXX)"
printf 'INSTAGRAM_VERSION=%s\nINSTAGRAM_PATCH_PROFILE=%s\nINSTAGRAM_TOOLCHAIN_VERSION=%s\nINSTAGRAM_APK_SHA256=%s\nHUSHGRAM_TAG=%s\nCUSTOM_PATCHES_VERSION=%s\n' "$version" "$profile" "$cli" "$hash" "$hush" "$custom" >"$tmp"
mv -f "$tmp" "$state"
echo "instagram: created $output"
