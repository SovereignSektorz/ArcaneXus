#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

APP="$HOME/ArcaneXus/apk_morningstar"
OUT="$HOME/ArcaneXus/build"
mkdir -p "$OUT/gen" "$OUT/obj" "$OUT/dex"

for pkg_bin in java aapt2 d8 apksigner; do
  if ! command -v "$pkg_bin" >/dev/null 2>&1; then
    pkg install -y openjdk-17 aapt2 d8 apksigner zip
    break
  fi
done

AJAR=$(find "${ANDROID_HOME:-$HOME}" /data/data/com.termux/files/usr -name 'android.jar' 2>/dev/null | head -n1 || true)
if [ -z "$AJAR" ]; then
  echo "android.jar not found; fetching android-34 platform jar..."
  mkdir -p "$HOME/android-sdk/platforms/android-34"
  curl -fsSL -L -o "$HOME/android-sdk/platforms/android-34/android.jar" \
    "https://github.com/Sable/android-platforms/raw/master/android-34/android.jar"
  AJAR="$HOME/android-sdk/platforms/android-34/android.jar"
fi

aapt2 link --manifest "$APP/AndroidManifest.xml" \
  -A "$APP/assets" -I "$AJAR" \
  -o "$OUT/base.apk" --java "$OUT/gen" --auto-add-overlay

javac --release 11 -cp "$AJAR" -d "$OUT/obj" \
  "$APP/src/com/arcanexus/morningstar/MainActivity.java" \
  "$OUT/gen/com/arcanexus/morningstar/R.java"

d8 --min-api 26 --lib "$AJAR" --output "$OUT/dex" \
  $(find "$OUT/obj" -name '*.class')

cp "$OUT/base.apk" "$OUT/MorningStarAI-unsigned.apk"
(cd "$OUT/dex" && zip -q -u "$OUT/MorningStarAI-unsigned.apk" classes.dex)

KS="$OUT/debug.keystore"
if [ ! -f "$KS" ]; then
  keytool -genkeypair -v -keystore "$KS" -storepass android \
    -alias androiddebugkey -keypass android -keyalg RSA \
    -keysize 2048 -validity 10000 -dname "CN=ArcaneXus,O=1121ROOT,C=US"
fi

apksigner sign --ks "$KS" --ks-pass pass:android \
  --out "$OUT/MorningStarAI.apk" "$OUT/MorningStarAI-unsigned.apk"

ls -lh "$OUT/MorningStarAI.apk"
sha256sum "$OUT/MorningStarAI.apk"
