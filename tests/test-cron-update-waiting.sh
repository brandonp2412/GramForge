#!/usr/bin/env bash
# A release that is not downloadable yet is retried quietly, then reported once.
set -euo pipefail
repo_dir="$(cd "$(dirname "$0")/.." && pwd)"
tmp_dir="$(mktemp -d)"
trap 'rm -rf "$tmp_dir"' EXIT
mkdir -p "$tmp_dir/lib" "$tmp_dir/bin"
cp "$repo_dir/cron-update.sh" "$tmp_dir/"
cp "$repo_dir/lib/config.sh" "$repo_dir/lib/matrix_notification.py" "$tmp_dir/lib/"
cat >"$tmp_dir/update-apps.sh" <<'EOF'
#!/usr/bin/env bash
echo "WAITING: Instagram 470.0.0.1.2 is not available to download yet" >&2
exit "${MOCK_STATUS:-75}"
EOF
cat >"$tmp_dir/bin/curl" <<'EOF'
#!/usr/bin/env bash
printf '%s\n' "$*" >>"$CURL_ARGS_FILE"
EOF
chmod +x "$tmp_dir/update-apps.sh" "$tmp_dir/bin/curl"
run() {
  env GRAMFORGE_CONFIG_FILE=/dev/null MATRIX_HOMESERVER=https://matrix.test MATRIX_ROOM_ID='!room:test' \
    MATRIX_ACCESS_TOKEN=test-token CURL_ARGS_FILE="$tmp_dir/sent" PATH="$tmp_dir/bin:$PATH" "$@" "$tmp_dir/cron-update.sh"
}
run
run
[[ ! -e "$tmp_dir/sent" ]] || { echo "Alerted while a retry was still likely to work" >&2; exit 1; }
since="$tmp_dir/.cron-waiting-since"
[[ -s "$since" ]]
echo "$(($(date +%s) - 260000))" >"$since"
run
run
[[ "$(grep -c 'stuck waiting' "$tmp_dir/sent")" == 1 ]] || { echo "Expected exactly one alert" >&2; exit 1; }
grep -q '470.0.0.1.2' "$tmp_dir/sent"
# A real failure ends the wait and is reported straight away.
if run MOCK_STATUS=1; then echo "Unexpected success" >&2; exit 1; fi
[[ ! -e "$since" ]]
[[ "$(wc -l <"$tmp_dir/sent")" -ge 2 ]]
echo "waiting updates: ok"
