#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
sdk="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-$HOME/Android/Sdk}}"
bt="${BUILD_TOOLS:-$sdk/build-tools/35.0.0}"
api="$sdk/platforms/android-35/android.jar"
src=app/src/main
out=build/local
mkdir -p "$out"
tmp=$(mktemp -d "$out/work.XXXXXX")
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp"/{classes,gen,dex}
sed 's|<manifest |<manifest package="dev.unwashide.yukino" |' "$src/AndroidManifest.xml" > "$tmp/AndroidManifest.xml"
"$bt/aapt2" compile --dir "$src/res" -o "$tmp/res.zip"
"$bt/aapt2" link -I "$api" -o "$tmp/base.apk" --min-sdk-version 30 --target-sdk-version 35 --version-code 3 --version-name 1.2 --java "$tmp/gen" --manifest "$tmp/AndroidManifest.xml" -A "$src/assets" "$tmp/res.zip"
java com.sun.tools.javac.Main -encoding UTF-8 -source 8 -target 8 -Xlint:-options -bootclasspath "$api:$bt/core-lambda-stubs.jar" -d "$tmp/classes" $(find "$src/java" "$tmp/gen" -name '*.java')
"$bt/d8" --release --lib "$api" --min-api 30 --output "$tmp/dex" $(find "$tmp/classes" -name '*.class')
(cd "$tmp/dex"; zip -0q ../base.apk classes.dex)
"$bt/zipalign" -f 4 "$tmp/base.apk" "$tmp/aligned.apk"
key="${YUKINO_KEYSTORE:-$out/local.jks}"
if [ ! -f "$key" ]; then
    (umask 077; keytool -genkeypair -keystore "$key" -keyalg RSA -keysize 3072 -validity 10000 -alias yukino -dname "CN=Yukino Android" -storepass:env YUKINO_PASSWORD)
fi
"$bt/apksigner" sign --ks "$key" --ks-pass env:YUKINO_PASSWORD --out "$out/Yukino.apk" "$tmp/aligned.apk"
"$bt/apksigner" verify --verbose "$out/Yukino.apk"
