#!/usr/bin/env bash
# Builds elephant-gun/android/build/elephant-gun.apk from index.html.
# Needs (Ubuntu): apt-get install aapt apksigner zipalign dalvik-exchange libandroid-23-java default-jdk
# Also needs npm (fonts) and Playwright (app icon).
# Android only installs an update signed with the same key. Keep your key safe and never commit it:
#   KEYSTORE=/path/to/key.jks KEYPASS=yourpassword ./build.sh
set -euo pipefail
cd "$(dirname "$0")"
JAR=/usr/lib/android-sdk/platforms/android-23/android.jar
KEYSTORE=${KEYSTORE:-$PWD/key.jks}; export KEYPASS=${KEYPASS:-elephantgun}
rm -rf build; mkdir -p build/{assets,classes,npm,res}
cp -r res/. build/res/

# 1. The page, with its two fonts stored inside the app so it works offline
(cd build/npm && npm pack --silent @fontsource/bowlby-one@5 @fontsource-variable/figtree@5 >/dev/null && for f in *.tgz; do mkdir "${f%.tgz}"; tar xzf "$f" -C "${f%.tgz}"; done)
cp build/npm/fontsource-bowlby*/package/files/bowlby-one-latin-400-normal.woff2 build/assets/bowlby.woff2
cp build/npm/fontsource-variable-figtree*/package/files/figtree-latin-wght-normal.woff2 build/assets/figtree.woff2
cat build/npm/*/package/LICENSE > build/assets/font-licenses.txt
python3 - <<'PY'
import re
s = open('../index.html').read()
css = '''<style>@font-face{font-family:"Bowlby One";src:url(bowlby.woff2)}@font-face{font-family:Figtree;font-weight:300 900;src:url(figtree.woff2)}</style>'''
s, n = re.subn(r'<link rel="stylesheet" href="https://fonts[^>]*>', css, s)
assert n == 1 and 'https://' not in s
open('build/assets/index.html', 'w').write(s)
PY

# 2. The icon, drawn from the game's own elephant
node icon.js build/res

# 3. Compile, pack, align, sign
javac -nowarn -source 8 -target 8 -bootclasspath $JAR -d build/classes src/com/elephantgun/game/*.java
dalvik-exchange --dex --min-sdk-version=26 --output=build/classes.dex build/classes
aapt package -f -M AndroidManifest.xml -S build/res -A build/assets -I $JAR -0 arsc -F build/raw.apk
(cd build && aapt add raw.apk classes.dex >/dev/null)
zipalign -f -p 4 build/raw.apk build/elephant-gun.apk
[ -f "$KEYSTORE" ] || keytool -genkeypair -keystore "$KEYSTORE" -storepass "$KEYPASS" -alias game -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Elephant Gun"
apksigner sign --ks "$KEYSTORE" --ks-key-alias game --ks-pass env:KEYPASS build/elephant-gun.apk
apksigner verify --verbose build/elephant-gun.apk | head -5
ls -l build/elephant-gun.apk
