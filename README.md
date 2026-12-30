# Terminal Tetris & Minesweeper

这个仓库目前收纳两个相互独立的小游戏项目：

| 项目 | 说明 | 入口 |
| --- | --- | --- |
| Terminal Tetris | 纯 Python 标准库实现的终端俄罗斯方块，零第三方依赖 | [`tetris.py`](tetris.py) |
| Minesweeper | 原生 Android WebView 壳 + 离线 HTML/CSS/JS 扫雷游戏 | [`minesweeper/`](minesweeper/README.md) |

> 仓库名沿用 `terminal-tetris`。扫雷作为子目录一并收纳；如果后续需要分别发布、配置不同协作者或 Issue 流程，建议再拆成两个独立仓库。

## 一、Terminal Tetris

### 快速开始

**Windows：** 双击 `start_tetris.bat`。脚本会依次查找 `py -3` 和 `python`；找不到 Python 时会提示安装。

**命令行：**

```bash
python tetris.py
```

需要 Python 3.8+。终端窗口建议至少为 **64 × 26**；窗口过小时会提示放大，放大后游戏自动继续。

### 操作方式

| 按键 | 功能 |
| --- | --- |
| `←` / `→` | 左右移动 |
| `↑` 或 `X` | 顺时针旋转 |
| `Z` | 逆时针旋转 |
| `↓` | 软降，每下降一格 `+1` 分 |
| `空格` | 硬降，每下降一格 `+2` 分 |
| `C` | 暂存当前方块（Hold） |
| `P` | 暂停 / 继续 |
| `R` | 重新开始 |
| `Q` 或 `Esc` | 退出游戏 |

### 计分与等级

| 消除行数 | 基础得分 |
| ---: | ---: |
| 1 | 100 |
| 2 | 300 |
| 3 | 500 |
| 4 | 800 |

得分 = 基础得分 × 当前等级；每消除 10 行升 1 级。下落间隔为：

```text
max(0.02, (0.8 - (level - 1) * 0.007) ** (level - 1))
```

等级显示可继续增长，但重力计算在 20 级时封顶，最小间隔为 `0.02` 秒。

### 实现要点

- 10×20 棋盘、7-bag 随机序列。
- 完整 SRS 旋转系统，包含 JLSTZ 与 I 型方块墙踢表。
- Ghost 落点预览、Hold 暂存和 Next 预览。
- 256 色方块、备用屏幕，退出后恢复原终端内容、标题和光标。
- Windows 端使用 `msvcrt` 与 Win32 控制台 API；其他平台使用 `termios`、`tty` 和 `select`。

## 二、Minesweeper（Android）

扫雷位于 [`minesweeper/android/`](minesweeper/android/)，由原生 Android WebView 壳和单文件离线游戏页面组成，不依赖 Gradle。

完整玩法、目录说明和构建参数见 [扫雷子项目 README](minesweeper/README.md)。

快速构建：

```bash
cd minesweeper/android
KEYSTORE_PASS="你的签名密码" bash build.sh
```

构建环境需要 JDK 17、Android SDK build-tools 35+ 与 platforms/android-36，并配置 `ANDROID_HOME` 和 `JAVA_HOME`。仓库不包含签名密钥或签名密码；首次构建会按脚本逻辑生成自签名 keystore。

## 仓库结构

```text
.
├── tetris.py              # 终端俄罗斯方块主程序
├── start_tetris.bat       # Windows 一键启动脚本
├── README.md              # 当前总览文档
├── .gitignore
└── minesweeper/
    ├── README.md          # 扫雷项目说明
    └── android/           # Android WebView 壳、游戏页面与构建脚本
```

## 开发检查

终端俄罗斯方块可执行语法检查：

```bash
python -m py_compile tetris.py
```

开发阶段曾对消行计分、旋转墙踢、暂停、重开、判负和小窗口恢复等逻辑进行自动化验证；当前仓库未附带独立测试文件。Android 构建与签名细节以 `minesweeper/README.md` 为准。

## 常见问题

- **找不到 Python**：安装 Python 3.8+ 并勾选加入 PATH，然后重新打开终端。
- **终端窗口太小**：放大到至少 64 列、26 行，游戏会自动恢复。
- **异常退出后终端显示异常**：执行 `reset` 恢复终端状态。
- **Android 构建失败**：确认 `ANDROID_HOME`、`JAVA_HOME`、build-tools 和 platform 版本符合扫雷 README 的要求。
