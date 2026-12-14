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
stock="${GRAMFORGE_STOCK_XAPK:-$HOME/.cache/gramforge/stock/instagram-stock.xapk}"
if [[ "${GRAMFORGE_SKIP_UPDATE_CHECK:-false}" != true ]]; then
  ./check-instagram-update.sh || die "HushGram release discovery or verification failed."
fi
manifest="$GRAMFORGE_RELEASE_DIR/release.json"
[[ -s "$manifest" && -f "$stock" ]] || die "Verified release manifest or stock XAPK missing."
echo "f94511e22f240683afb47c52f01db123824a61106eeffd7d4e8da3e0291d6fdc  $stock" | sha256sum -c --status || die "Stock XAPK digest mismatch."
version="$(jq -er '.target.version' "$manifest")"
[[ "$version" == 458.0.0.58.163 ]] || die "Stock compatibility is not validated for $version."
[[ "$(jq -er '.target.build' "$manifest")" == 386421780 ]] || die "Stock build compatibility is not validated."
custom_tag="$(jq -er '.assets.custom.tag' "$manifest")"
[[ "$custom_tag" =~ ^v[0-9]+([.][0-9]+)+$ ]] || die "Invalid custom patch bundle tag."
[[ "$(printf '%s\n' v2.0.2 "$custom_tag" | sort -V | head -n 1)" == v2.0.2 ]] ||
  die "Custom patch bundle predates validated Instagram 458 support."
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
  sha256sum build-instagram.sh tools/patch-hushgram-defaults.py tools/patch-reels-actions.py tools/patch-reels-not-interested.py tools/patch-comment-filter.py tools/patch-message-requests-link.py tools/patch-notification-prompts.py tools/patch-launcher-icon.py tools/normalize-apk.py tools/ensure-apktool.sh APKEditor.jar
  find assets/rotta-launcher assets/smali/not-interested -type f -print0 | sort -z | xargs -0 sha256sum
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
