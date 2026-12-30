# Mini Games Collection

这个仓库收纳多个相互独立的小游戏项目，各游戏放在自己的子目录中，便于分别运行、维护和扩展。

| 项目 | 说明 | 入口 |
| --- | --- | --- |
| Terminal Tetris | 纯 Python 标准库实现的终端俄罗斯方块，零第三方依赖 | [`tetris/README.md`](tetris/README.md) |
| Minesweeper | 原生 Android WebView 壳 + 离线 HTML/CSS/JS 扫雷游戏 | [`minesweeper/README.md`](minesweeper/README.md) |

## 快速开始

### 终端俄罗斯方块

```bash
cd tetris
python tetris.py
```

Windows 也可以直接双击 [`tetris/start_tetris.bat`](tetris/start_tetris.bat)。需要 Python 3.8+，终端建议至少 64×26。

完整操作、计分规则、SRS 墙踢和终端兼容说明见 [Tetris README](tetris/README.md)。

### Android 扫雷

扫雷项目位于 [`minesweeper/android/`](minesweeper/android/)，由原生 Android WebView 壳和单文件离线游戏页面组成，不依赖 Gradle。

```bash
cd minesweeper/android
KEYSTORE_PASS="你的签名密码" bash build.sh
```

构建环境需要 JDK 17、Android SDK build-tools 35+ 与 platforms/android-36，并配置 `ANDROID_HOME` 和 `JAVA_HOME`。详细参数见 [Minesweeper README](minesweeper/README.md)。

## 仓库结构

```text
.
├── README.md                  # 小游戏集合总览
├── .gitignore
├── tetris/
│   ├── README.md              # 终端俄罗斯方块说明
│   ├── tetris.py              # 游戏主程序
│   └── start_tetris.bat       # Windows 一键启动脚本
└── minesweeper/
    ├── README.md              # 扫雷项目说明
    └── android/               # Android WebView 壳、游戏页面与构建脚本
```

## 开发检查

```bash
cd tetris
python -m py_compile tetris.py
```

Android 构建、签名和版本配置以 [`minesweeper/README.md`](minesweeper/README.md) 为准。
