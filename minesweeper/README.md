# 扫雷 · Minesweeper (Android)

原生 Android 壳 + 离线 WebView 游戏页面。无 Gradle 依赖，纯 Android SDK 工具链（aapt2 / javac / d8 / zipalign / apksigner）手工构建。

## 目录

```
minesweeper/
└── android/
    ├── assets/index.html                     # 游戏本体（单文件 HTML+CSS+JS，可直接用浏览器打开）
    ├── java/com/doubao/minesweeper/MainActivity.java   # WebView 壳 + 返回键处理
    ├── res/values/strings.xml                # 应用名「扫雷」
    ├── res/values/styles.xml                 # 主题 AppTheme
    ├── res/drawable/ic_launcher.xml          # 矢量启动图标
    ├── AndroidManifest.xml
    └── build.sh                              # 一键构建脚本
```

## 构建

```bash
cd android
KEYSTORE_PASS="你的签名密码" bash build.sh
```

依赖：
- Android SDK：`$ANDROID_HOME`（默认 `/home/user/android-sdk`），需 build-tools 35+ 与 platforms/android-36
- JDK 17：`$JAVA_HOME`（默认 `/home/user/jdk/jdk-17.0.21.1+2`）

产物：`android/dist/扫雷-v1.0.0.apk`

签名：
- 仓库不包含 `keystore.jks`，也不包含任何签名密码。
- 首次构建时，如果 `android/keystore.jks` 不存在，会使用 `KEYSTORE_PASS` 自动生成自签名证书；别名默认 `minesweeper`，可用 `KEY_ALIAS` 覆盖。
- 如密钥密码与证书库密码不同，可额外设置 `KEY_PASS`。
- 生成 APK 与签名密钥不会自动加入版本控制。

## 玩法

- 点按格子翻开；长按 360ms 插旗（也有「挖开 / 插旗」模式条兜底）
- 首次点击保证 3×3 安全区
- 已翻开的数字格点按 = chord（周围旗数等于数字时一键展开）
- 难度：初级 9×9·10 雷 / 中级 16×16·40 雷 / 高级 16×30·99 雷（竖屏转置，可纵向滚动）
- 计时、剩余雷数、分难度最佳成绩（localStorage）、震动反馈、结算浮层
- 通关判定：翻开全部安全格，或把所有雷都插旗

## 应用信息

| 项 | 值 |
| --- | --- |
| 包名 | `com.doubao.minesweeper` |
| versionName / versionCode | 1.0.0 / 1 |
| minSdk / targetSdk | 21 / 34 |
| 权限 | `android.permission.VIBRATE` |
| 屏幕方向 | 竖屏 |
