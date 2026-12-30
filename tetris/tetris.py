#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
终端俄罗斯方块 (Terminal Tetris)
================================
纯 Python 标准库实现，零第三方依赖。

运行环境:
  - Windows 10/11: Windows Terminal、cmd.exe、PowerShell（需支持 ANSI/VT，现代 Windows 默认支持）
  - 也兼容 Linux / macOS 终端（用于开发测试）

运行:
  python tetris.py

操作:
  方向键 ← →    左右移动
  方向键 ↑ / X  顺时针旋转
  Z             逆时针旋转
  方向键 ↓      软降（每格 +1 分）
  空格          硬降（每格 +2 分）
  C             暂存 / 交换当前方块
  P             暂停 / 继续
  R             重新开始
  Q / Esc       退出

实现要点:
  - 10 x 20 棋盘，7-bag 随机序列
  - 完整 SRS 旋转系统 + 墙踢 (Wall Kick)
  - Ghost 落点预览、Hold 暂存、Next 预览
  - 计分：单行 100 / 双行 300 / 三行 500 / 四行 800，再乘以当前等级
  - 每消 10 行升 1 级，下落间隔按 (0.8 - (level-1) * 0.007) ^ (level-1) 计算
"""

import os
import random
import shutil
import sys
import time

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------

COLS = 10
ROWS = 20
GHOST = 9  # 占位标记：落点影子

PIECE_KEYS = ("I", "O", "T", "S", "Z", "J", "L")
INDEX_OF_KEY = {k: i + 1 for i, k in enumerate(PIECE_KEYS)}

# 每种方块 4 个旋转状态的 SRS 形状（(0,0) 为包围盒左上角）
SHAPES = {
    "I": [
        ["....", "XXXX", "....", "...."],
        ["..X.", "..X.", "..X.", "..X."],
        ["....", "....", "XXXX", "...."],
        [".X..", ".X..", ".X..", ".X.."],
    ],
    "O": [
        ["XX", "XX"],
        ["XX", "XX"],
        ["XX", "XX"],
        ["XX", "XX"],
    ],
    "T": [
        [".X.", "XXX", "..."],
        [".X.", ".XX", ".X."],
        ["...", "XXX", ".X."],
        [".X.", "XX.", ".X."],
    ],
    "S": [
        [".XX", "XX.", "..."],
        [".X.", ".XX", "..X"],
        ["...", ".XX", "XX."],
        ["X..", "XX.", ".X."],
    ],
    "Z": [
        ["XX.", ".XX", "..."],
        ["..X", ".XX", ".X."],
        ["...", "XX.", ".XX"],
        [".X.", "XX.", "X.."],
    ],
    "J": [
        ["X..", "XXX", "..."],
        [".XX", ".X.", ".X."],
        ["...", "XXX", "..X"],
        [".X.", ".X.", "XX."],
    ],
    "L": [
        ["..X", "XXX", "..."],
        [".X.", ".X.", ".XX"],
        ["...", "XXX", "X.."],
        ["XX.", ".X.", ".X."],
    ],
}

BOX = {k: len(SHAPES[k][0]) for k in PIECE_KEYS}

# 预计算每个旋转状态的格子偏移
CELLS = {}
for _k in PIECE_KEYS:
    CELLS[_k] = []
    for _rot in range(4):
        rows = SHAPES[_k][_rot]
        CELLS[_k].append(
            [(c, r) for r, line in enumerate(rows) for c, ch in enumerate(line) if ch == "X"]
        )

# SRS 墙踢表：(from_rot, to_rot) -> [(dx, dy_up), ...]
# 注意：SRS 表里的 y 轴向上为正；本游戏棋盘 y 轴向下为正，应用时 ny = y - dy_up
KICKS_JLSTZ = {
    (0, 1): [(0, 0), (-1, 0), (-1, 1), (0, -2), (-1, -2)],
    (1, 0): [(0, 0), (1, 0), (1, -1), (0, 2), (1, 2)],
    (1, 2): [(0, 0), (1, 0), (1, -1), (0, 2), (1, 2)],
    (2, 1): [(0, 0), (-1, 0), (-1, 1), (0, -2), (-1, -2)],
    (2, 3): [(0, 0), (1, 0), (1, 1), (0, -2), (1, -2)],
    (3, 2): [(0, 0), (-1, 0), (-1, -1), (0, 2), (-1, 2)],
    (3, 0): [(0, 0), (-1, 0), (-1, -1), (0, 2), (-1, 2)],
    (0, 3): [(0, 0), (1, 0), (1, 1), (0, -2), (1, -2)],
}

KICKS_I = {
    (0, 1): [(0, 0), (-2, 0), (1, 0), (-2, -1), (1, 2)],
    (1, 0): [(0, 0), (2, 0), (-1, 0), (2, 1), (-1, -2)],
    (1, 2): [(0, 0), (-1, 0), (2, 0), (-1, 2), (2, -1)],
    (2, 1): [(0, 0), (1, 0), (-2, 0), (1, -2), (-2, 1)],
    (2, 3): [(0, 0), (2, 0), (-1, 0), (2, 1), (-1, -2)],
    (3, 2): [(0, 0), (-2, 0), (1, 0), (-2, -1), (1, 2)],
    (3, 0): [(0, 0), (1, 0), (-2, 0), (1, -2), (-2, 1)],
    (0, 3): [(0, 0), (-1, 0), (2, 0), (-1, 2), (2, -1)],
}

LINE_SCORES = {1: 100, 2: 300, 3: 500, 4: 800}

# ---------------------------------------------------------------------------
# ANSI 颜色与渲染
# ---------------------------------------------------------------------------

RESET = "\x1b[0m"

BG_EMPTY = "\x1b[48;5;236m"  # 棋盘空格：深灰
BG_GHOST = "\x1b[48;5;240m"  # Ghost：中灰

COLOR_INDEX = {
    1: 51,   # I 青
    2: 220,  # O 黄
    3: 177,  # T 紫
    4: 47,   # S 绿
    5: 196,  # Z 红
    6: 33,   # J 蓝
    7: 208,  # L 橙
}
BG_BY_INDEX = {i: f"\x1b[48;5;{c}m" for i, c in COLOR_INDEX.items()}

SGR_TITLE = "\x1b[1;38;5;51m"
SGR_LABEL = "\x1b[1;38;5;250m"
SGR_VALUE = "\x1b[1;38;5;255m"
SGR_BORDER = "\x1b[38;5;244m"
SGR_DIM = "\x1b[38;5;245m"
SGR_WARN = "\x1b[1;38;5;220m"
SGR_BAD = "\x1b[1;38;5;196m"

PANEL_GAP = "   "

MIN_COLS = 64
MIN_ROWS = 26


def _render_cells(vals):
    """把一行单元格值渲染成「彩色双空格」块。"""
    parts = []
    for v in vals:
        if v == 0:
            parts.append(BG_EMPTY)
        elif v == GHOST:
            parts.append(BG_GHOST)
        else:
            parts.append(BG_BY_INDEX[v])
        parts.append("  ")
    parts.append(RESET)
    return "".join(parts)


def _preview_lines(key):
    """4x4 小预览图，返回 4 行渲染字符串。"""
    grid = [[0] * 4 for _ in range(4)]
    if key is not None:
        box = BOX[key]
        offset = (4 - box) // 2
        for cx, cy in CELLS[key][0]:
            gx, gy = cx + offset, cy + offset
            if 0 <= gx < 4 and 0 <= gy < 4:
                grid[gy][gx] = INDEX_OF_KEY[key]
    return [_render_cells(row) for row in grid]


def _panel_lines(game):
    """右侧信息栏，长度恰为 ROWS，按行对应。"""
    panel = [""] * ROWS

    panel[0] = f"{SGR_LABEL}NEXT{RESET}"
    nxt = _preview_lines(game.next_key if not game.game_over else None)
    for i in range(4):
        panel[1 + i] = nxt[i]

    panel[6] = f"{SGR_LABEL}HOLD{RESET}"
    hold = _preview_lines(game.hold_key)
    for i in range(4):
        panel[7 + i] = hold[i]

    panel[12] = f"{SGR_LABEL}SCORE  {SGR_VALUE}{game.score}{RESET}"
    panel[14] = f"{SGR_LABEL}LEVEL  {SGR_VALUE}{game.level}{RESET}"
    panel[16] = f"{SGR_LABEL}LINES  {SGR_VALUE}{game.lines}{RESET}"
    panel[18] = f"{SGR_LABEL}GRAVITY {SGR_VALUE}{gravity_interval(game.level):.2f}s{RESET}"
    return panel


def render_frame(game):
    """生成整帧字符串（含 ANSI 控制序列）。"""
    disp = [row[:] for row in game.board]

    p = game.piece
    if p is not None:
        gy = game.ghost_y()
        if gy is not None and gy != p.y:
            for cx, cy in CELLS[p.key][p.rot]:
                bx, by = p.x + cx, gy + cy
                if 0 <= by < ROWS and 0 <= bx < COLS and disp[by][bx] == 0:
                    disp[by][bx] = GHOST
        for cx, cy in CELLS[p.key][p.rot]:
            bx, by = p.x + cx, p.y + cy
            if 0 <= by < ROWS and 0 <= bx < COLS:
                disp[by][bx] = INDEX_OF_KEY[p.key]

    panel = _panel_lines(game)

    lines = []
    lines.append(f"  {SGR_TITLE}TETRIS{RESET}  {SGR_LABEL}终端版{RESET}")

    border = f"{SGR_BORDER}+{'-' * (COLS * 2)}+{RESET}"
    lines.append("  " + border)

    for y in range(ROWS):
        row = _render_cells(disp[y])
        lines.append(f"  {SGR_BORDER}|{RESET}{row}{SGR_BORDER}|{RESET}{PANEL_GAP}{panel[y]}")

    lines.append("  " + border)

    if game.game_over:
        status = (
            f"  {SGR_BAD}GAME OVER{RESET}  {SGR_LABEL}得分 {game.score}{RESET}"
            f"  {SGR_DIM}- 按 R 重开 - Q 退出{RESET}"
        )
    elif game.paused:
        status = f"  {SGR_WARN}已暂停{RESET}  {SGR_DIM}- 按 P 继续 - R 重开 - Q 退出{RESET}"
    else:
        status = f"  {SGR_DIM}←→ 移动   ↑/X 旋转   Z 逆转   ↓ 软降{RESET}"
    lines.append(status)
    lines.append(f"  {SGR_DIM}空格 硬降   C 暂存   P 暂停   R 重开   Q 退出{RESET}")

    body = "\r\n".join(line + f"{RESET}\x1b[K" for line in lines)
    return "\x1b[H" + body + "\x1b[J"


# ---------------------------------------------------------------------------
# 游戏逻辑
# ---------------------------------------------------------------------------


def gravity_interval(level):
    """官方下落速度公式（秒/格），下限 0.02s。"""
    lvl = max(1, min(level, 20))
    return max(0.02, (0.8 - (lvl - 1) * 0.007) ** (lvl - 1))


class Piece:
    __slots__ = ("key", "rot", "x", "y")

    def __init__(self, key, rot, x, y):
        self.key = key
        self.rot = rot
        self.x = x
        self.y = y


class Game:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.reset()

    # ---- 初始化 / 重开 ----

    def reset(self):
        self.board = [[0] * COLS for _ in range(ROWS)]
        self.score = 0
        self.lines = 0
        self.level = 1
        self.game_over = False
        self.paused = False
        self.fall_acc = 0.0
        self.hold_key = None
        self.can_hold = True
        self.piece = None
        self._bag = []
        self.next_key = self._take_from_bag()
        self._spawn_next()

    def _take_from_bag(self):
        if not self._bag:
            self._bag = list(PIECE_KEYS)
            self.rng.shuffle(self._bag)
        return self._bag.pop()

    # ---- 生成 ----

    def _collides(self, x, y, rot, key=None):
        if key is None:
            key = self.piece.key
        for cx, cy in CELLS[key][rot]:
            bx, by = x + cx, y + cy
            if bx < 0 or bx >= COLS or by >= ROWS:
                return True
            if by >= 0 and self.board[by][bx]:
                return True
        return False

    def _spawn(self, key):
        box = BOX[key]
        # y=0：整块完整出现在最上面几行，视觉更清楚；被顶上则直接判负
        self.piece = Piece(key, 0, (COLS - box) // 2, 0)
        self.fall_acc = 0.0
        if self._collides(self.piece.x, self.piece.y, self.piece.rot):
            self.piece = None
            self.game_over = True

    def _spawn_next(self):
        key = self.next_key
        self.next_key = self._take_from_bag()
        self.can_hold = True
        self._spawn(key)

    # ---- 操作 ----

    def move(self, dx):
        if self.game_over or self.paused or not self.piece:
            return False
        p = self.piece
        if not self._collides(p.x + dx, p.y, p.rot):
            p.x += dx
            return True
        return False

    def rotate(self, direction=1):
        if self.game_over or self.paused or not self.piece:
            return False
        p = self.piece
        if p.key == "O":
            return False
        new_rot = (p.rot + (1 if direction > 0 else 3)) % 4
        kicks = (KICKS_I if p.key == "I" else KICKS_JLSTZ).get((p.rot, new_rot), [(0, 0)])
        for dx, dy_up in kicks:
            nx = p.x + dx
            ny = p.y - dy_up
            if not self._collides(nx, ny, new_rot):
                p.x, p.y, p.rot = nx, ny, new_rot
                return True
        return False

    def step_down(self, soft=False):
        """下移一格；无法下移时立即锁定当前方块。"""
        if self.game_over or self.paused or not self.piece:
            return False
        p = self.piece
        if not self._collides(p.x, p.y + 1, p.rot):
            p.y += 1
            if soft:
                self.score += 1
                self.fall_acc = 0.0  # 软降后重新计重力，避免松手瞬间再掉一格
            return True
        self._lock_piece()
        return False

    def hard_drop(self):
        if self.game_over or self.paused or not self.piece:
            return
        p = self.piece
        dropped = 0
        while not self._collides(p.x, p.y + 1, p.rot):
            p.y += 1
            dropped += 1
        self.score += 2 * dropped
        self._lock_piece()

    def hold(self):
        if self.game_over or self.paused or not self.piece or not self.can_hold:
            return False
        cur = self.piece.key
        if self.hold_key is None:
            self.hold_key = cur
            self._spawn_next()
            self.can_hold = False
        else:
            swap = self.hold_key
            self.hold_key = cur
            self._spawn(swap)
            self.can_hold = False
        return True

    # ---- 锁定 / 消行 ----

    def _lock_piece(self):
        p = self.piece
        if p is None:
            return
        topout = False
        for cx, cy in CELLS[p.key][p.rot]:
            bx, by = p.x + cx, p.y + cy
            if by < 0:
                topout = True
                continue
            self.board[by][bx] = INDEX_OF_KEY[p.key]
        self.piece = None

        kept = [row for row in self.board if not all(row)]
        cleared = ROWS - len(kept)
        if cleared:
            self.board = [[0] * COLS for _ in range(cleared)] + kept
            self.score += LINE_SCORES[cleared] * self.level
            self.lines += cleared
            self.level = self.lines // 10 + 1

        self.fall_acc = 0.0
        if topout:
            self.game_over = True
            return
        self._spawn_next()

    def ghost_y(self):
        p = self.piece
        if p is None:
            return None
        y = p.y
        while not self._collides(p.x, y + 1, p.rot):
            y += 1
        return y


# ---------------------------------------------------------------------------
# 终端 / 键盘输入
# ---------------------------------------------------------------------------


def _char_action(ch):
    return {
        " ": "hard",
        "x": "cw",
        "z": "ccw",
        "c": "hold",
        "p": "pause",
        "r": "restart",
        "q": "quit",
        "\x1b": "quit",
        "\x03": "quit",
    }.get(ch.lower())


_windows_old_title = None
_windows_old_out_mode = None


def _enable_windows_vt():
    """开启 Windows 控制台的 VT/ANSI 转义处理。"""
    global _windows_old_title, _windows_old_out_mode
    try:
        import ctypes
        from ctypes import wintypes

        k32 = ctypes.windll.kernel32
        k32.GetStdHandle.argtypes = [ctypes.c_int]
        k32.GetStdHandle.restype = wintypes.HANDLE
        k32.GetConsoleMode.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        k32.GetConsoleMode.restype = wintypes.BOOL
        k32.SetConsoleMode.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        k32.SetConsoleMode.restype = wintypes.BOOL
        k32.GetConsoleTitleW.argtypes = [wintypes.LPWSTR, wintypes.DWORD]
        k32.GetConsoleTitleW.restype = wintypes.DWORD
        k32.SetConsoleTitleW.argtypes = [wintypes.LPCWSTR]
        k32.SetConsoleTitleW.restype = wintypes.BOOL

        handle = k32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        if not handle or handle == wintypes.HANDLE(-1).value:
            return False
        mode = wintypes.DWORD()
        if not k32.GetConsoleMode(handle, ctypes.byref(mode)):
            return False
        ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004
        _windows_old_out_mode = mode.value
        if not (mode.value & ENABLE_VIRTUAL_TERMINAL_PROCESSING):
            if not k32.SetConsoleMode(handle, mode.value | ENABLE_VIRTUAL_TERMINAL_PROCESSING):
                return False
        try:
            buf = ctypes.create_unicode_buffer(1024)
            if k32.GetConsoleTitleW(buf, 1024):
                _windows_old_title = buf.value
            k32.SetConsoleTitleW("俄罗斯方块 - Terminal Tetris")
        except Exception:
            pass
        return True
    except Exception:
        return False


def _restore_windows_title():
    if os.name != "nt":
        return
    try:
        import ctypes

        k32 = ctypes.windll.kernel32
        if _windows_old_title is not None:
            k32.SetConsoleTitleW.argtypes = [ctypes.c_wchar_p]
            k32.SetConsoleTitleW(_windows_old_title)
        if _windows_old_out_mode is not None:
            k32.GetStdHandle.argtypes = [ctypes.c_int]
            k32.GetStdHandle.restype = ctypes.c_void_p
            k32.SetConsoleMode.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
            k32.SetConsoleMode(k32.GetStdHandle(-11), _windows_old_out_mode)
    except Exception:
        pass


class Terminal:
    def __init__(self):
        self.is_windows = os.name == "nt"
        self._fd = None
        self._saved_termios = None
        self._pending = b""

    # ---- 进入 / 退出全屏（备用屏）----

    def enter(self):
        if self.is_windows:
            import msvcrt  # noqa: F401

            if not _enable_windows_vt():
                raise RuntimeError(
                    "无法启用控制台 ANSI 模式。\n"
                    "请直接在 Windows Terminal、cmd 或 PowerShell 窗口中运行（不要通过管道重定向）。"
                )
        else:
            import termios
            import tty

            self._fd = sys.stdin.fileno()
            self._saved_termios = termios.tcgetattr(self._fd)
            tty.setraw(self._fd)
        self.write("\x1b[?1049h\x1b[?25l\x1b[2J\x1b[H")

    def leave(self):
        try:
            self.write(f"{RESET}\x1b[?25h\x1b[?1049l")
        finally:
            if not self.is_windows and self._saved_termios is not None:
                import termios

                termios.tcsetattr(self._fd, termios.TCSADRAIN, self._saved_termios)
                self._saved_termios = None
            _restore_windows_title()

    def write(self, text):
        sys.stdout.write(text)
        sys.stdout.flush()

    # ---- 键盘读取 ----

    def read_keys(self):
        if self.is_windows:
            return self._read_windows()
        return self._read_posix()

    def _read_windows(self):
        import msvcrt

        keys = []
        while msvcrt.kbhit():
            ch = msvcrt.getwch()
            if ch in ("\x00", "\xe0"):  # 方向键等扩展键
                scan = msvcrt.getwch()  # 扫描码紧跟在事件里，直接读取
                act = {"H": "up", "P": "down", "K": "left", "M": "right"}.get(scan)
                if act:
                    keys.append(act)
                continue
            act = _char_action(ch)
            if act:
                keys.append(act)
        return keys

    def _read_posix(self):
        import select

        if self._fd is None:
            return []
        keys = []
        r, _, _ = select.select([self._fd], [], [], 0)
        if not r:
            return []
        chunk = os.read(self._fd, 64)
        if not chunk:
            return ["quit"]
        buf = self._pending + chunk
        self._pending = b""
        i = 0
        n = len(buf)
        while i < n:
            b = buf[i : i + 1]
            if b == b"\x1b":
                if i + 1 < n and buf[i + 1 : i + 2] == b"[":
                    if i + 2 >= n:
                        # 序列没读全，留到下次
                        self._pending = buf[i:]
                        break
                    code = buf[i + 2 : i + 3]
                    act = {b"A": "up", b"B": "down", b"C": "right", b"D": "left"}.get(code)
                    if act:
                        keys.append(act)
                    i += 3
                    continue
                keys.append("quit")
                i += 1
                continue
            act = _char_action(b.decode("ascii", errors="ignore"))
            if act:
                keys.append(act)
            i += 1
        return keys


def get_terminal_size():
    try:
        size = shutil.get_terminal_size(fallback=(120, 30))
        return size.columns, size.lines
    except Exception:
        return 120, 30


# ---------------------------------------------------------------------------
# 主循环
# ---------------------------------------------------------------------------


def run():
    term = Terminal()
    try:
        term.enter()
    except Exception as exc:
        print(exc)
        return 1

    game = Game()
    try:
        last_time = time.perf_counter()
        need_render = True
        small = False

        while True:
            now = time.perf_counter()
            dt = now - last_time
            last_time = now
            if dt > 0.25:  # 防止休眠或卡顿后瞬间下落过多
                dt = 0.25

            cols, rows_n = get_terminal_size()
            too_small = cols < MIN_COLS or rows_n < MIN_ROWS

            dirty = False
            for action in term.read_keys():
                if action == "quit":
                    return 0
                if action == "restart":
                    game.reset()
                    dirty = True
                    continue
                if game.game_over:
                    continue
                if action == "pause":
                    game.paused = not game.paused
                    dirty = True
                    continue
                if game.paused:
                    continue
                if action == "left":
                    if game.move(-1):
                        dirty = True
                elif action == "right":
                    if game.move(1):
                        dirty = True
                elif action == "down":
                    game.step_down(soft=True)
                    dirty = True
                elif action == "hard":
                    game.hard_drop()
                    dirty = True
                elif action in ("up", "cw"):
                    if game.rotate(1):
                        dirty = True
                elif action == "ccw":
                    if game.rotate(-1):
                        dirty = True
                elif action == "hold":
                    if game.hold():
                        dirty = True

            # 重力（窗口太小的时候暂停；放大后自动继续）
            if not too_small and not game.paused and not game.game_over and game.piece is not None:
                interval = gravity_interval(game.level)
                game.fall_acc += dt
                guard = 0
                while (
                    game.fall_acc >= interval
                    and not game.game_over
                    and game.piece is not None
                    and guard < 32
                ):
                    guard += 1
                    game.fall_acc -= interval
                    game.step_down(soft=False)
                    dirty = True
                    interval = gravity_interval(game.level)

            if too_small:
                if not small or dirty or need_render:
                    term.write(
                        "\x1b[H\x1b[2J"
                        + f"{SGR_WARN}窗口太小（当前 {cols}x{rows_n}）{RESET}\r\n"
                        + f"{SGR_WARN}请把终端放大到至少 {MIN_COLS}x{MIN_ROWS}，游戏会自动继续。{RESET}\r\n\r\n"
                        + f"{SGR_DIM}按 Q 退出{RESET}"
                    )
                small = True
                need_render = False
                dirty = False
            else:
                if small:
                    small = False
                    term.write("\x1b[2J")
                    dirty = True
                if dirty or need_render:
                    term.write(render_frame(game))
                    need_render = False
                    dirty = False

            time.sleep(0.01)
    finally:
        term.leave()


def main():
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(errors="replace")
        except Exception:
            pass
    return run()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
