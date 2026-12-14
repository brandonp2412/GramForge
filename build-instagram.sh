#!/usr/bin/env bash
# Shared production and isolated QA build pipeline.
set -euo pipefail
shopt -s inherit_errexit
cd "$(dirname "${BASH_SOURCE[0]}")"
root=$PWD
mode="${GRAMFORGE_BUILD_MODE:-production}"
[[ "$mode" == production || "$mode" == qa ]] || exit 2
if [[ "$mode" == production ]]; then source lib/config.sh; fi
: "${HIDE_HOME:=true}" "${HIDE_REELS:=false}" "${HIDE_DIRECT:=false}" "${HIDE_SEARCH:=false}" "${HIDE_PROFILE:=false}" "${HIDE_CREATE:=false}"
: "${GRAMFORGE_DEBUG_LOGGING:=false}"
[[ "$GRAMFORGE_DEBUG_LOGGING" == true || "$GRAMFORGE_DEBUG_LOGGING" == false ]] || { echo "GRAMFORGE_DEBUG_LOGGING must be true or false" >&2; exit 2; }
[[ $# -eq 2 ]] || { echo "Usage: $0 <official-stock.xapk> <candidate-output-directory>" >&2; exit 2; }
stock="$(realpath "$1")"
mkdir -p "$2"
out="$(realpath "$2")"
[[ "$out" != "$root" && "$out" != "$root/"* ]] || { echo "Refusing any repository output directory" >&2; exit 2; }
for helper in assets/smali/not-interested/NotInterestedTapper.smali 'assets/smali/not-interested/NotInterestedTapper$1.smali'; do
  [[ -f "$helper" ]] || { echo "Missing required helper: $helper" >&2; exit 2; }
done
work="$(mktemp -d "$out/work.XXXXXX")"
echo "Build work directory: $work"
release_dir="$(realpath "${GRAMFORGE_RELEASE_DIR:-$HOME/.cache/gramforge/releases}")"
manifest="$release_dir/release.json"
[[ -f "$manifest" ]] || { echo "ERROR: verified release manifest missing." >&2; exit 1; }
jq -e '.schema == 1 and .target.version == "458.0.0.58.163" and .target.build == "386421780"' "$manifest" >/dev/null
custom_tag="$(jq -er '.assets.custom.tag' "$manifest")"
[[ "$custom_tag" =~ ^v[0-9]+([.][0-9]+)+$ ]]
[[ "$(printf '%s\n' v2.0.2 "$custom_tag" | sort -V | head -n 1)" == v2.0.2 ]]
asset() {
  local role="$1" name digest path
  name="$(jq -er --arg r "$role" '.assets[$r].name' "$manifest")"
  digest="$(jq -er --arg r "$role" '.assets[$r].sha256' "$manifest")"
  [[ "$name" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ && "$digest" =~ ^[a-f0-9]{64}$ ]]
  path="$release_dir/$role/$name"
  echo "$digest  $path" | sha256sum -c --status
  printf '%s\n' "$path"
}
hush_bundle="$(asset hushgram)"
custom_bundle="$(asset custom)"
cli_jar="$(asset cli)"
# QA and production use exactly the same released patch inputs.
java_bin="${GRAMFORGE_JAVA_BIN:-java}"
if ! "$java_bin" -jar "$cli_jar" --help >/dev/null 2>&1; then
  echo "ERROR: selected Java cannot run the verified Morphe CLI." >&2
  exit 1
fi
apktool="$(realpath "$(./tools/ensure-apktool.sh)")"
sdk="${ANDROID_HOME:-/opt/android-sdk}"
apksigner="${APKSIGNER:-$(find "$sdk/build-tools" -name apksigner -type f | sort -V | tail -1)}"
[[ -x "$apksigner" ]]
echo "f94511e22f240683afb47c52f01db123824a61106eeffd7d4e8da3e0291d6fdc  $stock" | sha256sum -c
# Check every original split before merging. Never accept an unsigned input.
python3 - "$stock" "$work/original" <<'PYVERIFY'
import pathlib, sys, zipfile
root=pathlib.Path(sys.argv[2]); root.mkdir()
with zipfile.ZipFile(sys.argv[1]) as z:
    names=[n for n in z.namelist() if n.endswith(".apk")]
    assert names and len({pathlib.Path(n).name for n in names})==len(names)
    for name in names: (root/pathlib.Path(name).name).write_bytes(z.read(name))
PYVERIFY
for split in "$work/original/"*.apk; do
  certs="$("$apksigner" verify --print-certs "$split")"
  grep -Eq 'certificate SHA-256 digest: (3a10c50c18ba937506c2875e9047be74f8fd8b86fae2ff9feaa50a81fcb4c014|5f3e50f435583c9ae626302a71f7340044087a7e2c60adacfc254205a993e305)' <<< "$certs"
done
"$java_bin" -jar APKEditor.jar m -i "$stock" -o "$work/stock.apk"
stock_info="$("$java_bin" -jar APKEditor.jar info -i "$work/stock.apk")"
grep -Fx 'package="com.instagram.android"' <<< "$stock_info"
grep -Fx 'VersionName="458.0.0.58.163"' <<< "$stock_info"
grep -Fx 'VersionCode="386421780"' <<< "$stock_info"
"$java_bin" -jar "$apktool" d -f -p "$work/framework" -o "$work/stock-decoded" "$work/stock.apk"
for patch in patch-reels-actions patch-reels-not-interested patch-comment-filter patch-message-requests-link patch-notification-prompts; do
  python3 "tools/$patch.py" "$work/stock-decoded"
done
python3 tools/patch-launcher-icon.py "$work/stock-decoded" assets/rotta-launcher
"$java_bin" -jar "$apktool" b -p "$work/framework" "$work/stock-decoded" -o "$work/custom.apk"
python3 tools/normalize-apk.py "$work/custom.apk" "$work/custom-normalized.apk"
# Only include the features required for GramForge; no unrelated HushGram modifications.
cp -L "$cli_jar" "$work/morphe-cli.jar"
patches=("HushGram settings" "Restore trust on re-signed builds" "Hide ads" "Hide paid partnership Reels" "Group Instagram's notifications" "Open reel links on that reel" "Hide New message button and suggestions" "Hide Instants" "Hide suggested accounts in DMs" "Hide suggested accounts in Reels" "Hide suggested people on profiles" "Hide suggested posts" "Hide the Reels tab" "Start on x86 devices" "Remove build expired popup")
args=()
if [[ "$mode" == qa ]]; then
  clone_args=(-e "Install next to Instagram" -O packageName=com.instagram.android.gramforgehushqa -O appName=GramForge-Hush-QA)
  expected_package=com.instagram.android.gramforgehushqa
  extra_expected=("Install next to Instagram")
else
  clone_args=()
  extra_expected=()
  expected_package=com.instagram.android
fi
for patch in "${patches[@]}"; do args+=(-e "$patch"); done
"$java_bin" -jar "$work/morphe-cli.jar" patch "$work/custom-normalized.apk" -f --exclusive \
  -p "$hush_bundle" "${args[@]}" "${clone_args[@]}" \
  -p "$custom_bundle" \
  -r "$out/patch-report.json" -o "$work/hush.apk"
expected="$(printf '%s\n' "${patches[@]}" "${extra_expected[@]}" | jq -R . | jq -s 'sort')"
jq -e --argjson expected "$expected" '
  .success == true and .failedPatches == []
  and .packageName == "com.instagram.android" and .packageVersion == "458.0.0.58.163"
  and (.appliedPatches | sort) == $expected
  and ([.stepResults[] | select(.success != true)] | length == 0)
  and (["PATCHING","REBUILDING","SIGNING"] - [.stepResults[].step] | length == 0)
' "$out/patch-report.json"
"$java_bin" -jar "$apktool" d -f -p "$work/framework" -o "$work/hush-decoded" "$work/hush.apk"
python3 tools/patch-hushgram-defaults.py "$work/hush-decoded" --hide-home "$HIDE_HOME" --hide-reels "$HIDE_REELS" --hide-direct "$HIDE_DIRECT" --hide-search "$HIDE_SEARCH" --hide-profile "$HIDE_PROFILE" --hide-create "$HIDE_CREATE" --debug-logging "$GRAMFORGE_DEBUG_LOGGING"
"$java_bin" -jar "$apktool" b -p "$work/framework" "$work/hush-decoded" -o "$work/final-unsigned.apk"
python3 tools/normalize-apk.py "$work/final-unsigned.apk" "$work/final-normalized.apk"
# Production never uses the QA key, and QA never reads production credentials.
zipalign="$(dirname "$apksigner")/zipalign"
"$zipalign" -f -p 4 "$work/final-normalized.apk" "$work/aligned.apk"
if [[ "$mode" == qa ]]; then
  testkey="$out/qa.p12"
  if [[ ! -f "$testkey" ]]; then
    keytool -genkeypair -keystore "$testkey" -storetype PKCS12 -storepass gramforge-qa -keypass gramforge-qa -alias gramforge-qa -keyalg RSA -keysize 2048 -validity 3650 -dname CN=GramForge-QA
    chmod 600 "$testkey"
  fi
  "$apksigner" sign --ks "$testkey" --ks-pass pass:gramforge-qa --ks-key-alias gramforge-qa --out "$work/final.apk" "$work/aligned.apk"
else
  : "${GRAMFORGE_EXPECTED_SIGNER_SHA256:?Pin the current production signing certificate}"
  [[ "$GRAMFORGE_EXPECTED_SIGNER_SHA256" =~ ^[a-f0-9]{64}$ ]]
  [[ -f "$GRAMFORGE_KEYSTORE" ]]
  "$apksigner" sign --ks "$GRAMFORGE_KEYSTORE" --ks-pass env:GRAMFORGE_KEYSTORE_PASSWORD --key-pass env:GRAMFORGE_KEY_PASSWORD --ks-key-alias "$GRAMFORGE_KEY_ALIAS" --out "$work/final.apk" "$work/aligned.apk"
  actual_signer="$("$apksigner" verify --print-certs "$work/final.apk" | sed -nE 's/^.*certificate SHA-256 digest: ([0-9a-f]{64})$/\1/p' | sort -u)"
  [[ "$actual_signer" == "$GRAMFORGE_EXPECTED_SIGNER_SHA256" ]] || { echo "ERROR: production signing certificate mismatch." >&2; exit 1; }
fi
"$apksigner" verify "$work/final.apk"
final_info="$("$java_bin" -jar APKEditor.jar info -i "$work/final.apk")"
grep -Fx "package=\"$expected_package\"" <<< "$final_info"
grep -Fx 'VersionName="458.0.0.58.163"' <<< "$final_info"
grep -Fx 'VersionCode="386421780"' <<< "$final_info"
mv "$work/final.apk" "$out/gramforge.apk"
echo "Verified $mode candidate: $out/gramforge.apk"
