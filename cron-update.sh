#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

JAVA_TMP_DIR="${GRAMFORGE_JAVA_TMPDIR:-$PWD/.tools/java-tmp}"
mkdir -p "$JAVA_TMP_DIR"
export JAVA_TOOL_OPTIONS="-Djava.io.tmpdir=$JAVA_TMP_DIR${JAVA_TOOL_OPTIONS:+ $JAVA_TOOL_OPTIONS}"

# shellcheck source=lib/config.sh
source lib/config.sh

# Device configuration belongs to the host, never to this public repository.
adb_serial="${GRAMFORGE_ADB_SERIAL:-}"
adb_expected_model="${GRAMFORGE_ADB_EXPECTED_MODEL:-}"
adb_only="${GRAMFORGE_ADB_ONLY:-false}"
if [[ "$adb_only" != true && "$adb_only" != false ]]; then
  printf 'GRAMFORGE_ADB_ONLY must be true or false.\n' >&2
  exit 1
fi
if [[ "$adb_only" == true && -z "$adb_serial" ]]; then
  printf 'GRAMFORGE_ADB_SERIAL is required for ADB-only delivery.\n' >&2
  exit 1
fi
if [[ -n "$adb_serial" && -z "$adb_expected_model" ]]; then
  printf 'GRAMFORGE_ADB_EXPECTED_MODEL is required for safe ADB installation.\n' >&2
  exit 1
fi

matrix_enabled=false
if [[ -n "${MATRIX_HOMESERVER:-}${MATRIX_ROOM_ID:-}${MATRIX_ACCESS_TOKEN:-}" ]]; then
  : "${MATRIX_HOMESERVER:?MATRIX_HOMESERVER is required when Matrix notifications are enabled}"
  : "${MATRIX_ROOM_ID:?MATRIX_ROOM_ID is required when Matrix notifications are enabled}"
  : "${MATRIX_ACCESS_TOKEN:?MATRIX_ACCESS_TOKEN is required when Matrix notifications are enabled}"
  matrix_enabled=true
  matrix_room_path="$(python3 -c 'import sys, urllib.parse; print(urllib.parse.quote(sys.argv[1], safe=""))' "$MATRIX_ROOM_ID")"
fi

publish_enabled=false
if [[ "$adb_only" != true && -n "${APK_PUBLIC_DIR:-}${APK_PUBLIC_URL:-}" ]]; then
  : "${APK_PUBLIC_DIR:?APK_PUBLIC_DIR is required when publishing is enabled}"
  : "${APK_PUBLIC_URL:?APK_PUBLIC_URL is required when publishing is enabled}"
  publish_enabled=true
fi

matrix_send() {
  [[ "$matrix_enabled" == true ]] || return 0
  local payload=$1 txn
  txn="gramforge-$(date +%s%N)-$RANDOM"
  curl -fsS -X PUT \
    -H "Authorization: Bearer $MATRIX_ACCESS_TOKEN" \
    -H "Content-Type: application/json" \
    --data-binary "$payload" \
    "$MATRIX_HOMESERVER/_matrix/client/v3/rooms/$matrix_room_path/send/m.room.message/$txn" >/dev/null
}

handle_update_failure() {
  local kind="${1:-update}" fingerprint previous message payload title target details
  # Avoid duplicate alerts for the same incompatibility when APKtool's
  # temporary paths and timing information change between retry attempts.
  local errors upstream candidate discovery_failed=false
  candidate="$(sed -nE 's/^GRAMFORGE_CANDIDATE_HUSHGRAM=(v[0-9]+(\.[0-9]+)+)$/\1/p' "$LOG_FILE" | tail -n 1)"
  if grep -Fxq 'ERROR: HushGram release discovery or verification failed.' "$LOG_FILE"; then
    discovery_failed=true
  fi
  errors="$(grep '^ERROR:' "$LOG_FILE" || true)"
  if [[ -n "$errors" ]]; then
    upstream="$(awk -F= '$1 == "HUSHGRAM_TAG" || $1 == "CUSTOM_PATCHES_VERSION" || $1 == "CLI_VERSION" { print }' .update-state 2>/dev/null || true)"
    if [[ "$discovery_failed" == true ]]; then
      upstream="HUSHGRAM_CANDIDATE=${candidate:-unknown}"
    fi
    fingerprint="$(printf '%s\n%s\n' "$upstream" "$errors" | sha256sum | awk '{print $1}')"
  else
    fingerprint="$(tail -n 12 "$LOG_FILE" | sha256sum | awk '{print $1}')"
  fi
  # A crash may leave no ERROR line; report the end of the log instead of nothing.
  details="$(printf '%s' "${errors:-$(tail -n 8 "$LOG_FILE")}" | tail -n 8 | head -c 2400)"
  previous="$(cat "$FAILURE_STATE" 2>/dev/null || true)"
  if [[ "$fingerprint" != "$previous" ]]; then
    if [[ "$kind" == patch ]]; then
      title="GramForge patch needs coding work"
      if [[ "$discovery_failed" == true ]]; then
        title="GramForge release needs attention"
        target="${candidate:-unknown}"
        message="HushGram $target could not be verified. Existing installed app unchanged.
$details"
      else
        target="$(awk -F= '$1 == "HUSHGRAM_TAG" { print $2 }' .update-state 2>/dev/null || true)"
        message="HushGram ${target:-unknown} could not be patched. Existing installed app unchanged.
$details"
      fi
    elif [[ "$kind" == waiting ]]; then
      title="GramForge update is stuck waiting"
      message="Still retrying every run. Existing installed app unchanged.
$details"
    else
      title="GramForge update needs attention"
      message="$(tail -n 8 "$LOG_FILE" | head -c 3000)"
    fi
    if [[ "$matrix_enabled" == true ]]; then
      payload="$(python3 lib/matrix_notification.py --title "$title" --error-log "$message")"
      if ! matrix_send "$payload"; then
        printf 'GramForge: Matrix failure alert could not be delivered; will retry.\n' >&2
        return 1
      fi
    fi
    printf '%s\n' "$fingerprint" >"$FAILURE_STATE"
  fi
}

apk_payload_fingerprint() {
  local apk="$1"
  [[ -f "$apk" ]] || return 1
  python3 - "$apk" <<'PY'
import hashlib
import re
import sys
import zipfile

path = sys.argv[1]

def content_hash(archive, info):
    digest = hashlib.sha256()
    with archive.open(info) as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()

rows = []
dex_payloads = []
with zipfile.ZipFile(path) as archive:
    for info in archive.infolist():
        if info.is_dir():
            continue
        name = info.filename
        upper = name.upper()
        if upper.startswith("META-INF/") and (
            upper == "META-INF/MANIFEST.MF"
            or upper.endswith((".SF", ".RSA", ".DSA", ".EC"))
        ):
            continue
        digest = content_hash(archive, info)
        if re.fullmatch(r"classes(?:\d+)?\.dex", name):
            dex_payloads.append((digest, info.file_size))
        else:
            rows.append((name, info.file_size, digest))

for digest, size in sorted(dex_payloads):
    rows.append(("<dex>", size, digest))

canonical = hashlib.sha256()
for name, size, digest in sorted(rows):
    canonical.update(name.encode("utf-8"))
    canonical.update(b"\0")
    canonical.update(str(size).encode("ascii"))
    canonical.update(b"\0")
    canonical.update(digest.encode("ascii"))
    canonical.update(b"\n")
print(canonical.hexdigest())
PY
}

LOG_FILE=".cron-update.log"
FAILURE_STATE=".cron-failure-state"
NOTIFY_STATE=".cron-notify-state"
NOTIFY_METADATA=".cron-notify-metadata"
ADB_INSTALL_STATE=".cron-adb-install-state"
WAITING_STATE=".cron-waiting-since"

fail_adb_install() {
  local message="$1"
  printf '%s\n' "$message" >>"$LOG_FILE"
  printf '%s\n' "$message" >&2
  handle_update_failure
  exit 1
}
before_version="$(awk -F= '$1 == "INSTAGRAM_VERSION" { print $2 }' .patched-app-state 2>/dev/null || true)"
before_profile="$(awk -F= '$1 == "INSTAGRAM_PATCH_PROFILE" { print $2 }' .patched-app-state 2>/dev/null || true)"
before_release_tag="$(awk -F= '$1 == "HUSHGRAM_TAG" { print $2 }' .patched-app-state 2>/dev/null || true)"
before_patches_tag="$(awk -F= '$1 == "CUSTOM_PATCHES_VERSION" { print $2 }' .patched-app-state 2>/dev/null || true)"
before_payload=""
if [[ -n "$before_version" && -f "apk/instagram-patched-$before_version.apk" ]]; then
  before_payload="$(apk_payload_fingerprint "apk/instagram-patched-$before_version.apk")"
fi

# Migrate the old version/profile checkpoint to a canonical APK payload fingerprint.
# This deliberately ignores signing metadata, ZIP layout, and classesN.dex numbering,
# so toolchain-only rebuilds do not masquerade as app updates.
notified="$(cat "$NOTIFY_STATE" 2>/dev/null || true)"
if [[ "$notified" != payload-v1:* && -n "$before_payload" ]]; then
  notified="payload-v1:$before_payload"
  printf '%s\n' "$notified" >"$NOTIFY_STATE"
fi

# Track the last successfully announced release, rather than the last build.
# Otherwise a failed Matrix send loses its version/profile changelog on retry.
if [[ ! -f "$NOTIFY_METADATA" && -n "$before_payload" && "$notified" == "payload-v1:$before_payload" ]]; then
  printf 'INSTAGRAM_VERSION=%s\nINSTAGRAM_PATCH_PROFILE=%s\nHUSHGRAM_TAG=%s\nCUSTOM_PATCHES_VERSION=%s\n' \
    "$before_version" "$before_profile" "$before_release_tag" "$before_patches_tag" >"$NOTIFY_METADATA"
fi
notified_release_tag="$(awk -F= '$1 == "HUSHGRAM_TAG" { print $2 }' "$NOTIFY_METADATA" 2>/dev/null || true)"
notified_patches_tag="$(awk -F= '$1 == "CUSTOM_PATCHES_VERSION" { print $2 }' "$NOTIFY_METADATA" 2>/dev/null || true)"

update_status=0
./update-apps.sh >"$LOG_FILE" 2>&1 || update_status=$?
if [[ "$update_status" == 75 ]]; then
  # A download source is behind or offline. The timer retries, so only speak up
  # when it has lasted long enough that it will probably not fix itself.
  waiting_since="$(cat "$WAITING_STATE" 2>/dev/null || true)"
  if [[ ! "$waiting_since" =~ ^[0-9]+$ ]]; then
    waiting_since="$(date +%s)"
    printf '%s\n' "$waiting_since" >"$WAITING_STATE"
  fi
  if (( $(date +%s) - waiting_since >= ${GRAMFORGE_WAIT_ALERT_SECONDS:-259200} )); then
    sed -i 's/^WAITING:/ERROR:/' "$LOG_FILE"
    handle_update_failure waiting
  fi
  exit 0
fi
rm -f "$WAITING_STATE"
if [[ "$update_status" != 0 ]]; then
  handle_update_failure patch
  exit 1
fi

after_version="$(awk -F= '$1 == "INSTAGRAM_VERSION" { print $2 }' .patched-app-state 2>/dev/null || true)"
after_profile="$(awk -F= '$1 == "INSTAGRAM_PATCH_PROFILE" { print $2 }' .patched-app-state 2>/dev/null || true)"
after_release_tag="$(awk -F= '$1 == "HUSHGRAM_TAG" { print $2 }' .patched-app-state 2>/dev/null || true)"
after_patches_tag="$(awk -F= '$1 == "CUSTOM_PATCHES_VERSION" { print $2 }' .patched-app-state 2>/dev/null || true)"
[[ -n "$after_version" ]] || { printf 'Patched Instagram version is missing after update.\n' >&2; exit 1; }
apk="apk/instagram-patched-$after_version.apk"
[[ -f "$apk" ]] || { printf 'Expected patched APK not found: %s\n' "$apk" >&2; exit 1; }
after_payload="$(apk_payload_fingerprint "$apk")"
after="payload-v1:$after_payload"
notified="$(cat "$NOTIFY_STATE" 2>/dev/null || true)"

# Installation has its own checkpoint, independent of publication/Matrix. If
# ADB is offline or the install fails, the next timer run retries the same APK.
# Use the full signed file hash: successful install means these exact bytes.
if [[ -n "$adb_serial" ]]; then
  installed_hash="$(cat "$ADB_INSTALL_STATE" 2>/dev/null || true)"
  current_hash="sha256:$(sha256sum "$apk" | awk '{print $1}')"
  if [[ "$current_hash" != "$installed_hash" ]]; then
    command -v adb >/dev/null 2>&1 || fail_adb_install 'ADB install failed: adb is unavailable.'
    command -v timeout >/dev/null 2>&1 || fail_adb_install 'ADB install failed: timeout is unavailable.'
    if ! timeout 10s adb -s "$adb_serial" get-state >/dev/null 2>&1; then
      # Reconnect TCP debugging on later runs if the phone went offline.
      if [[ "$adb_serial" == *:* ]]; then
        timeout 15s adb connect "$adb_serial" >/dev/null 2>&1 || true
      fi
    fi
    model="$(timeout 15s adb -s "$adb_serial" shell getprop ro.product.model 2>/dev/null | tr -d '\r' || true)"
    [[ "$model" == "$adb_expected_model" ]] || fail_adb_install 'ADB install failed: configured target is offline or its model does not match.'
    # Do not replace an app while the user might be interacting with the device.
    # Unknown device state also defers; preserve the install checkpoint for retry.
    # mScreenOnFully is no use here: Always On Display keeps it true while asleep.
    power="$(timeout 10s adb -s "$adb_serial" shell dumpsys power 2>/dev/null || true)"
    window="$(timeout 10s adb -s "$adb_serial" shell dumpsys window 2>/dev/null || true)"
    if ! grep -Eq '^[[:space:]]*mWakefulness=(Asleep|Dozing)[[:space:]]*$' <<< "$power" ||
       ! grep -Eq '(^|[[:space:]])mAwake=false([[:space:]]|$)' <<< "$window"; then
      printf '%s\n' 'ADB install deferred: device is active or idle state is unknown.' >> "$LOG_FILE"
      exit 0
    fi
    timeout 240s adb -s "$adb_serial" install -r "$apk" >/dev/null 2>&1 ||
      fail_adb_install 'ADB install failed: check connection, storage, or signing certificate.'
    install_state_tmp="$(mktemp "${ADB_INSTALL_STATE}.XXXXXX")"
    printf '%s\n' "$current_hash" >"$install_state_tmp"
    mv -f "$install_state_tmp" "$ADB_INSTALL_STATE"
  fi
fi

# ADB-only delivery never publishes APKs, but still announces new
# *successfully installed* patched builds on Matrix exactly once.
if [[ "$after" != "$notified" ]]; then
  download_url=""
  if [[ "$publish_enabled" == true ]]; then
    build_hash="$(sha256sum "$apk" | awk '{print substr($1, 1, 12)}')"
    published_name="instagram-patched-$after_version-$build_hash.apk"
    install -m 0644 "$apk" "$APK_PUBLIC_DIR/$published_name"
    download_url="$APK_PUBLIC_URL/$published_name"
  fi

  if [[ "$matrix_enabled" == true ]]; then
    if [[ "$adb_only" == true ]]; then
      payload="$(python3 lib/matrix_notification.py \
        --title "GramForge patch installed" \
        --version "$after_version" --release-tag "$after_release_tag" \
        --installed-device "$adb_expected_model")"
    else
      payload="$(python3 lib/matrix_notification.py \
        --title "GramForge APK ready" \
        --version "$after_version" \
        --release-tag "$after_release_tag" --previous-release-tag "$notified_release_tag" \
        --patches-tag "$after_patches_tag" --previous-patches-tag "$notified_patches_tag" \
        --url "$download_url")"
    fi
    matrix_send "$payload"
  fi
  printf '%s\n' "$after" >"$NOTIFY_STATE"
  printf 'INSTAGRAM_VERSION=%s\nINSTAGRAM_PATCH_PROFILE=%s\nHUSHGRAM_TAG=%s\nCUSTOM_PATCHES_VERSION=%s\n' \
    "$after_version" "$after_profile" "$after_release_tag" "$after_patches_tag" >"$NOTIFY_METADATA"
fi

: >"$FAILURE_STATE"
