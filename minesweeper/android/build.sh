#!/usr/bin/env bash
# 扫雷 APK 构建脚本（不依赖 Gradle，直接用 Android SDK 工具链）
set -e

SDK="${ANDROID_HOME:-/home/user/android-sdk}"
BT="$SDK/build-tools/35.0.0"
PLATFORM="$SDK/platforms/android-36/android.jar"
JDK="${JAVA_HOME:-/home/user/jdk/jdk-17.0.21.1+2}"
WORK="build"
OUT="dist"
PKG="com/doubao/minesweeper"
APK_NAME="扫雷-v1.0.0.apk"

KEYSTORE="${KEYSTORE:-keystore.jks}"
KEY_ALIAS="${KEY_ALIAS:-minesweeper}"
KEYSTORE_PASS="${KEYSTORE_PASS:-}"
KEY_PASS="${KEY_PASS:-$KEYSTORE_PASS}"

cd "$(dirname "$0")"

if [ -z "$KEYSTORE_PASS" ]; then
  echo "错误：请先设置签名密码环境变量 KEYSTORE_PASS，例如：" >&2
  echo "  KEYSTORE_PASS='你的签名密码' ./build.sh" >&2
  exit 1
fi

echo "==> 0. 清理"
rm -rf "$WORK" && mkdir -p "$WORK/res" "$WORK/gen" "$WORK/classes" "$WORK/dex" "$OUT"

echo "==> 1. 编译资源 (aapt2 compile)"
"$BT/aapt2" compile --dir res -o "$WORK/res.zip"

echo "==> 2. 链接资源包 + assets"
"$BT/aapt2" link \
  -o "$WORK/base.apk" \
  -I "$PLATFORM" \
  --manifest AndroidManifest.xml \
  -R "$WORK/res.zip" \
  -A assets \
  --java "$WORK/gen" \
  --min-sdk-version 21 \
  --target-sdk-version 34 \
  --auto-add-overlay

echo "==> 3. 编译 Java (javac 8 目标)"
"$JDK/bin/javac" -source 8 -target 8 -encoding UTF-8 \
  -classpath "$PLATFORM" \
  -d "$WORK/classes" \
  "$WORK/gen/$PKG/R.java" \
  "java/com/doubao/minesweeper/MainActivity.java" 2>&1 | grep -v "bootstrap class path" || true

echo "==> 4. 转 dex (d8)"
"$BT/d8" --lib "$PLATFORM" --min-api 21 --output "$WORK/dex" \
  $(find "$WORK/classes" -name "*.class")

echo "==> 5. 打包 APK"
cp "$WORK/base.apk" "$WORK/app.apk"
( cd "$WORK" && zip -q -j app.apk dex/classes.dex )

echo "==> 6. 对齐 (zipalign)"
"$BT/zipalign" -f -p 4 "$WORK/app.apk" "$WORK/app-aligned.apk"

echo "==> 7. 签名"
if [ ! -f "$KEYSTORE" ]; then
  "$JDK/bin/keytool" -genkeypair -v \
    -keystore "$KEYSTORE" -alias "$KEY_ALIAS" \
    -keyalg RSA -keysize 2048 -validity 10000 \
    -storepass "$KEYSTORE_PASS" -keypass "$KEY_PASS" \
    -dname "CN=Doubao Minesweeper, OU=Mobile, O=Doubao, L=Zhengzhou, ST=Henan, C=CN" >/dev/null 2>&1
  echo "    已生成签名密钥 $KEYSTORE"
fi

"$BT/apksigner" sign \
  --ks "$KEYSTORE" --ks-key-alias "$KEY_ALIAS" \
  --ks-pass "pass:$KEYSTORE_PASS" --key-pass "pass:$KEY_PASS" \
  --v1-signing-enabled true --v2-signing-enabled true \
  --out "$OUT/$APK_NAME" "$WORK/app-aligned.apk"

echo "==> 8. 校验"
"$BT/apksigner" verify --print-certs "$OUT/$APK_NAME" | head -6
"$BT/aapt" dump badging "$OUT/$APK_NAME" | head -3
ls -lh "$OUT/$APK_NAME"
echo "✅ 构建完成: $OUT/$APK_NAME"
