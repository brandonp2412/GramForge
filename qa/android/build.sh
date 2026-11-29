#!/usr/bin/env bash
# QA-only test APK; cannot target or use production GramForge.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
[[ $# -eq 1 ]] || { echo "Usage: $0 <existing QA build directory>" >&2; exit 2; }
qa="$(realpath "$1")"
[[ -f "$qa/gramforge.apk" && -f "$qa/qa.p12" ]]
sdk="${ANDROID_HOME:-/opt/android-sdk}"
build_tools="$(find "$sdk/build-tools" -maxdepth 1 -mindepth 1 -type d | sort -V | tail -1)"
android_jar="$sdk/platforms/android-35/android.jar"
java -jar ../../APKEditor.jar info -i "$qa/gramforge.apk" | grep -Fx 'package="com.instagram.android.gramforgehushqa"'
work="$(mktemp -d "$qa/fixtures.XXXXXX")"
mkdir -p "$work/classes" "$work/dex"
javac --release 8 -classpath "$android_jar" -d "$work/classes" FilterFixtures.java
jar cf "$work/fixtures.jar" -C "$work/classes" .
"$build_tools/d8" --lib "$android_jar" --min-api 28 --output "$work/dex" "$work/fixtures.jar"
"$build_tools/aapt2" link -I "$android_jar" --manifest AndroidManifest.xml -o "$work/base.apk"
(cd "$work/dex" && zip -q "$work/base.apk" classes.dex)
"$build_tools/zipalign" -f 4 "$work/base.apk" "$work/aligned.apk"
"$build_tools/apksigner" sign --ks "$qa/qa.p12" --ks-pass pass:gramforge-qa --ks-key-alias gramforge-qa --out "$work/fixture.apk" "$work/aligned.apk"
cert() { "$build_tools/apksigner" verify --print-certs "$1" | sed -n 's/.*certificate SHA-256 digest: //p'; }
[[ -n "$(cert "$work/fixture.apk")" && "$(cert "$work/fixture.apk")" == "$(cert "$qa/gramforge.apk")" ]]
mv "$work/fixture.apk" "$qa/fixture-qa.apk"
echo "$qa/fixture-qa.apk"
