#!/bin/bash
# Android SDK nélkül is megy: aapt, zipalign, apksigner (Ubuntu csomagok), r8.jar (Google) és android-all (Maven Central).
# RES_JAR: erőforrásokhoz egy régebbi android.jar (pl. android-sdk-platform-23), mert az aapt nem olvassa a 35-öst.
# ANDROID_JAR, R8_JAR, KEYSTORE, KEY_PASS (fájl a jelszóval) kell hozzá.
set -eu
cd "$(dirname "$0")"
: "${ANDROID_JAR:?}" "${R8_JAR:?}" "${KEYSTORE:?}" "${KEY_PASS:?}"
apk=$(python3 -c "import json,re,unicodedata as u;n=json.load(open('../src/nev.json'))['hu'];print(re.sub('[^A-Za-z0-9]+','-',u.normalize('NFD',n).encode('ascii','ignore').decode()))")-$(grep -oP 'versionName="\K[^"]+' AndroidManifest.xml).apk
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
mkdir -p "$t/assets" "$t/c" output
sed 's/target="_blank"/target="_self"/g' ../proba.html > "$t/assets/index.html"
javac -nowarn --release 8 -cp "$ANDROID_JAR" -d "$t/c" MainActivity.java Ertesito.java 2>&1 | grep -v JAVA_TOOL || true
java -cp "$R8_JAR" com.android.tools.r8.D8 --release --min-api 26 --lib "$ANDROID_JAR" --output "$t" "$t"/c/hu/kgkiranytu/proba/*.class
aapt package -f -M AndroidManifest.xml -I "${RES_JAR:-$ANDROID_JAR}" -S res -A "$t/assets" -F "$t/raw.apk"
(cd "$t" && zip -qj raw.apk classes.dex)
zipalign -f 4 "$t/raw.apk" "$t/al.apk"
apksigner sign --ks "$KEYSTORE" --ks-pass "file:$KEY_PASS" --ks-key-alias proba --out "output/$apk" "$t/al.apk"
rm -f output/*.idsig
apksigner verify --verbose --min-sdk-version 26 "output/$apk" | head -5
