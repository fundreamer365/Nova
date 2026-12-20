import sys, os
if sys.stdout is None: sys.stdout = open(os.devnull, "w")     # exe без консоли: print() не должен падать
if sys.stderr is None: sys.stderr = open(os.devnull, "w")

VERSION = "7.6.0"                      # ← именно эту строку читает самообновление; при выпуске правь её и тег релиза (v7.0.0)
REPO = "fundreamer365/Nova"

from difflib import SequenceMatcher
import html as htmllib, zipfile, shutil
import asyncio, ast, base64, ctypes, difflib, hashlib, io, json, math, operator, queue, random, re, subprocess, threading, time, webbrowser
from collections import deque
from pathlib import Path
from urllib.parse import quote
import numpy as np, psutil, requests, sounddevice as sd
import speech_recognition as sr, edge_tts
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
import pygame
from PySide6.QtCore import Qt, QTimer, QObject, Signal, QPointF
from PySide6.QtGui import (QColor, QPainter, QPen, QBrush, QRadialGradient, QPainterPath, QFont, QTextCharFormat, QTextCursor,
                           QTextBlockFormat, QIcon, QImage, QKeySequence, QShortcut, QAction, QPalette)
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
                               QLineEdit, QComboBox, QTextBrowser, QTextEdit, QScrollArea, QDialog, QSlider, QFileDialog,
                               QMessageBox, QFrame, QSystemTrayIcon, QMenu, QAbstractButton)

FROZEN = getattr(sys, "frozen", False)
SELF = Path(sys.executable if FROZEN else __file__).resolve()
API, RAW = f"https://api.github.com/repos/{REPO}", f"https://raw.githubusercontent.com/{REPO}"
UA = {"User-Agent": f"Nova/{VERSION}", "Accept": "application/vnd.github+json"}
HOME = Path.home() / ".nova"
CACHE = HOME / "cache"


def resource(name):
    """Файл, лежащий рядом со скриптом (или внутри exe, если собрано PyInstaller)."""
    base = Path(getattr(sys, "_MEIPASS", SELF.parent))
    return base / name


def known_dir(name):
    """Настоящая папка Windows (рабочий стол часто лежит в OneDrive, а не в ~/Desktop)."""
    if os.name == "nt":
        try:
            import winreg
            key = {"Desktop": "Desktop", "Documents": "Personal", "Pictures": "My Pictures", "Music": "My Music", "Videos": "My Video",
                   "Downloads": "{374DE290-123F-4565-9164-39C4925E467B}"}[name]
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
                p = Path(os.path.expandvars(winreg.QueryValueEx(k, key)[0]))
                if p.exists(): return p
        except Exception: pass
    return Path.home() / name


VOICES = {"Светлана (рус)": "ru-RU-SvetlanaNeural", "Дмитрий (рус)": "ru-RU-DmitryNeural",
          "Polina (укр)": "uk-UA-PolinaNeural",
          "Ava · multilingual": "en-US-AvaMultilingualNeural", "Andrew · multilingual": "en-US-AndrewMultilingualNeural",
          "Emma · multilingual": "en-US-EmmaMultilingualNeural", "Brian · multilingual": "en-US-BrianMultilingualNeural",
          "Aria (en)": "en-US-AriaNeural", "Guy (en)": "en-US-GuyNeural"}
LANGS = {"Русский": "ru-RU", "English": "en-US", "Українська": "uk-UA", "Deutsch": "de-DE"}
STYLES = {"Коротко": "1–2 предложения", "Обычно": "2–4 предложения", "Подробно": "5–8 предложений"}
MIC_DEFAULT = "По умолчанию"
DEFAULT_CFG = dict(
    name="Нова", voice="Светлана (рус)", rate=8, pitch=0, volume=100, tts=True, sync_text=True,
    mic=MIC_DEFAULT, mic_sens=2.5, silence=0.9, max_rec=20, wait_speech=8, lang="ru-RU", auto=False,
    ai=True, ai_model="llama-3.3-70b-versatile", ai_key="", ai_url="", ai_style="Коротко", ai_timeout=40, history_len=12, learn=True, persona="Дружелюбная",
    font_size=11, topmost=False, opacity=100, theme="Аврора", copy_on_select=False, city="",
    ver=7, wake=True, wake_aliases="", conv_window=25, wake_chime=True, speak_typed=True,
    autosave=True, autosave_dir=str(HOME / "chats"), autosave_fmt="txt", autosave_sec=30, autosave_keep=30, restore_chat=False,
    work_dir=str(known_dir("Desktop") / "Nova"), allow_control=True, allow_power=True, allow_shell=False, confirm_actions=True,
    vision=True, img_side=1280,
    auto_update=True, update_hours=6, auto_install=False, autostart=False, tray_close=False,
    hotkey="ctrl+alt+space", hotkey_on=True, skin="Волны", ui_theme="Ночь",
    remote_on=False, remote_port=8765,
    tg_on=False, tg_token="", tg_owner=0, tg_hello=True, license="")
UI_KEYS = {"font_size", "topmost", "opacity", "theme"}

BG, PANEL, CARD, TEXT, MUTE = "#0b0d1a", "#151932", "#1f2547", "#eceeff", "#7f86b8"
PINK, VIO, CYAN = "#ff6b8b", "#7c5cff", "#38e1e6"

UI_PALETTES = {
    "Ночь": dict(BG="#0b0d1a", PANEL="#151932", CARD="#1f2547", TEXT="#eceeff", MUTE="#7f86b8", PINK="#ff6b8b", VIO="#7c5cff", CYAN="#38e1e6"),
    "Графит": dict(BG="#111214", PANEL="#1a1c1f", CARD="#272a2f", TEXT="#e8e9ea", MUTE="#8a8f98", PINK="#ff6b8b", VIO="#7c5cff", CYAN="#38e1e6"),
    "Лес": dict(BG="#0a1410", PANEL="#12211a", CARD="#1d3427", TEXT="#e6f4ea", MUTE="#7fa08a", PINK="#ff8fa3", VIO="#40916c", CYAN="#95d5b2"),
    "Бордо": dict(BG="#150a10", PANEL="#241019", CARD="#391a2b", TEXT="#f8e8ee", MUTE="#b0809a", PINK="#ff6b8b", VIO="#c2185b", CYAN="#ffb3c6"),
    "Океан": dict(BG="#07131f", PANEL="#0e2234", CARD="#173551", TEXT="#e6f1fb", MUTE="#7a98b3", PINK="#ff9f6b", VIO="#2f80ed", CYAN="#56ccf2"),
}
try:     # тема окна читается до построения интерфейса, поэтому меняется после перезапуска
    _pal = UI_PALETTES.get(json.loads((Path.home() / ".nova" / "memory.json").read_text("utf-8")).get("cfg", {}).get("ui_theme", "Ночь"))
except Exception:
    _pal = None
if _pal:
    BG, PANEL, CARD, TEXT, MUTE, PINK, VIO, CYAN = (_pal[k] for k in ("BG", "PANEL", "CARD", "TEXT", "MUTE", "PINK", "VIO", "CYAN"))

THEMES = {"Аврора": (PINK, VIO, CYAN), "Океан": ("#4cc9f0", "#4361ee", "#7ae7c7"), "Закат": ("#ff9f1c", "#ff4d6d", "#c77dff"),
          "Неон": ("#39ff14", "#00f5d4", "#f15bb5"), "Лёд": ("#b8c0ff", "#74c0fc", "#e0fbfc"),
          "Роза": ("#ff8fab", "#fb6f92", "#ffc2d1"), "Лес": ("#95d5b2", "#40916c", "#d8f3dc"),
          "Золото": ("#ffd166", "#ef8354", "#fff1c1"), "Космос": ("#9d4edd", "#5a189a", "#e0aaff"),
          "Монохром": ("#ffffff", "#adb5bd", "#dee2e6")}
PERSONAS = {"Дружелюбная": "Ты дружелюбный голосовой помощник.",
            "Саркастичная": "Ты остроумный помощник с лёгким сарказмом, но всегда по делу и без грубости.",
            "Пират": "Ты весёлый пират-помощник: говоришь с морскими словечками, но отвечаешь по делу.",
            "Профессор": "Ты увлечённый профессор: объясняешь с яркими примерами и аналогиями.",
            "Сказочница": "Ты добрая сказочница: отвечаешь образно и тепло.",
            "Лаконичная": "Ты предельно лаконичный помощник: только суть, без вступлений."}
DUR_RE = r"\d+(?:[.,]\d+)?\s*(?:сек\w*|мин\w*|час\w*|ч\b)|полтора\s+час\w*|полчаса|\b(?:час|минуту|секунду)\b"
SYSTEM_ARGS = {"блокнот": "notepad", "калькулятор": "calc", "проводник": "explorer", "диспетчер задач": "taskmgr",
               "пэйнт": "mspaint", "paint": "mspaint", "настройки": "ms-settings:", "параметры": "ms-settings:",
               "командную строку": "cmd", "терминал": "wt"}
ALIASES = {"хром": "chrome", "гугл хром": "chrome", "дискорд": "discord", "стим": "steam", "телеграм": "telegram",
           "спотифай": "spotify", "юнити": "unity hub", "ворд": "word", "эксель": "excel", "обс": "obs studio",
           "браузер": "chrome", "майнкрафт": "minecraft launcher", "фаерфокс": "firefox"}
SITES = {"ютуб": "youtube.com", "youtube": "youtube.com", "гугл": "google.com", "гитхаб": "github.com", "вк": "vk.com",
         "вконтакте": "vk.com", "почту": "mail.google.com", "карты": "maps.google.com", "твич": "twitch.tv",
         "itch": "itch.io", "тикток": "tiktok.com", "переводчик": "translate.google.com"}
DAYS = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"]
MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"]
AI_URL = "https://api.groq.com/openai/v1/chat/completions"
# сервис: (адрес, модель, где взять бесплатный ключ). Модели у сервисов меняются: если пишет «нет такой модели», поправь поле «Модель».
AI_PROVIDERS = {
    "Groq": (AI_URL, "llama-3.3-70b-versatile", "https://console.groq.com/keys"),
    "Google Gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "gemini-2.5-flash",
                      "https://aistudio.google.com/apikey"),
    "OpenRouter": ("https://openrouter.ai/api/v1/chat/completions", "meta-llama/llama-3.3-70b-instruct:free",
                   "https://openrouter.ai/keys"),
    "Ollama (на этом компьютере)": ("http://localhost:11434/v1/chat/completions", "qwen2.5:3b", "https://ollama.com/download"),
    "Pollinations": ("https://gen.pollinations.ai/v1/chat/completions", "openai", "https://enter.pollinations.ai"),
}
DETAILS_RE = re.compile(r"\n\s*-{3,}")
MAX_ATT = 10
IMG_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
TEXT_EXT = {".txt", ".md", ".py", ".js", ".ts", ".json", ".csv", ".html", ".css", ".xml", ".yaml", ".yml", ".log", ".ini", ".cfg",
            ".toml", ".cs", ".java", ".cpp", ".c", ".h", ".sql", ".bat", ".ps1", ".sh", ".lua", ".gd", ".rs", ".go", ".php", ".kt"}
PATH_RE = re.compile(r"[A-Za-z]:[\\/][^\s`\"'<>|?*]+")
KNOWN = {"загрузки": "Downloads", "документы": "Documents", "рабочий стол": "Desktop", "картинки": "Pictures",
         "изображения": "Pictures", "музыка": "Music", "музыку": "Music", "видео": "Videos", "скриншоты": "Pictures/Nova"}
KEYS = {"энтер": 0x0D, "enter": 0x0D, "ввод": 0x0D, "эскейп": 0x1B, "escape": 0x1B, "esc": 0x1B, "таб": 0x09, "tab": 0x09,
        "пробел": 0x20, "space": 0x20, "бэкспейс": 0x08, "backspace": 0x08, "удалить": 0x2E, "delete": 0x2E, "del": 0x2E,
        "вверх": 0x26, "вниз": 0x28, "влево": 0x25, "вправо": 0x27, "виндовс": 0x5B, "win": 0x5B, "винда": 0x5B,
        "ctrl": 0x11, "контрол": 0x11, "control": 0x11, "alt": 0x12, "альт": 0x12, "shift": 0x10, "шифт": 0x10,
        "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22, "printscreen": 0x2C}
KEYS.update({f"f{i}": 0x6F + i for i in range(1, 13)})
RU2EN = dict(zip("йцукенгшщзфывапролдячсмить", "qwertyuiopasdfghjklzxcvbnm"))
EXT_KEYS = {0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E, 0x5B}
SETTINGS_PAGES = {"wifi": "network-wifi", "вайфай": "network-wifi", "wi-fi": "network-wifi", "звука": "sound", "звук": "sound",
                  "экрана": "display", "дисплея": "display", "bluetooth": "bluetooth", "блютуз": "bluetooth",
                  "обновления": "windowsupdate", "приложений": "appsfeatures", "батареи": "batterysaver", "принтеров": "printers"}

QSS = """
QMainWindow, QDialog, QScrollArea, #central, #body { background: $BG; }
QWidget { color: $TEXT; font-family: 'Segoe UI'; font-size: 13px; }
QLabel { background: transparent; }
QTextBrowser { background: $PANEL; border: none; border-radius: 18px; padding: 8px; selection-background-color: $VIO; selection-color: #fff; }
QLineEdit { background: $PANEL; border: 1px solid $CARD; border-radius: 21px; padding: 0 16px; min-height: 40px; selection-background-color: $VIO; }
QLineEdit:focus { border: 1px solid $VIO; }
#findbar { background: $PANEL; border-radius: 14px; }
#findbar QLineEdit { min-height: 28px; border-radius: 14px; background: $CARD; border: none; }
#abar { background: $PANEL; border-radius: 14px; }
QPushButton { background: $CARD; border: none; border-radius: 19px; padding: 0 16px; min-height: 38px; }
QPushButton:hover { background: $VIO; }
QPushButton#accent { background: $CYAN; color: #07202a; font-weight: 600; }
QPushButton#accent:hover { background: #7cf0f4; }
QPushButton#icon { min-width: 38px; max-width: 38px; padding: 0; font-size: 16px; }
QPushButton#chip { min-height: 22px; border-radius: 11px; padding: 0 10px; font-size: 11px; }
QPushButton#chip:hover { background: $PINK; }
QComboBox { background: $PANEL; border: 1px solid $CARD; border-radius: 14px; padding: 6px 12px; min-height: 22px; }
QComboBox:hover { border-color: $VIO; }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView { background: $PANEL; selection-background-color: $VIO; border: 1px solid $CARD; outline: none; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 4px 2px; }
QScrollBar::handle:vertical { background: $CARD; border-radius: 3px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: $VIO; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QSlider::groove:horizontal { height: 5px; background: $CARD; border-radius: 2px; }
QSlider::sub-page:horizontal { background: $VIO; border-radius: 2px; }
QSlider::handle:horizontal { background: #fff; width: 14px; margin: -5px 0; border-radius: 7px; }
QMenu { background: $CARD; border: 1px solid $PANEL; padding: 6px; }
QMenu::item { padding: 6px 24px; border-radius: 6px; }
QMenu::item:selected { background: $VIO; }
QMenu::item:disabled { color: $MUTE; }
QMenu::separator { height: 1px; background: $PANEL; margin: 4px 8px; }
QMessageBox { background: $BG; }
QToolTip { background: $CARD; color: $TEXT; border: 1px solid $VIO; padding: 4px; }
"""
for _k, _v in dict(BG=BG, PANEL=PANEL, CARD=CARD, TEXT=TEXT, MUTE=MUTE, PINK=PINK, VIO=VIO, CYAN=CYAN).items():
    QSS = QSS.replace("$" + _k, _v)


# ---------- утилиты ----------
def tts_clean(s):
    s = re.sub(r"```.*?```", " ", s, flags=re.S)
    s = re.sub(r"[*_`#>]|[\U0001F300-\U0001FAFF]", "", s)
    for a, b in ((" ГБ", " гигабайт"), ("%", " процентов"), ("°C", " градусов"), ("&", " и "), ("—", ", ")):
        s = s.replace(a, b)
    return s.strip()


def sentences(s):
    return [x.strip() for x in re.split(r"(?<=[.!?…])\s+|\n+", s) if x.strip()]


def split_long(items, n=200):
    """Режем очень длинные предложения: короткие куски синтезируются быстрее и параллельно."""
    out = []
    for s in items:
        while len(s) > n:
            k = s.rfind(", ", 0, n)
            if k < 40: k = s.rfind(" ", 0, n)
            if k < 40: k = n
            out.append(s[:k + 1].strip()); s = s[k + 1:].strip()
        if s: out.append(s)
    return out


def parse_duration(t):
    s = 0.0
    if "полчаса" in t: s += 1800
    if re.search(r"полтора\s+час", t): s += 5400
    for n, u in re.findall(r"(\d+(?:[.,]\d+)?)\s*(сек\w*|мин\w*|час\w*|ч\b)", t):
        s += float(n.replace(",", ".")) * (1 if u.startswith("сек") else 60 if u.startswith("мин") else 3600)
    if s == 0:
        if re.search(r"\bчас\b", t): s = 3600
        elif re.search(r"\bминуту\b", t): s = 60
        elif re.search(r"\bсекунду\b", t): s = 1
    return int(s)


def fmt_dur(s):
    h, r = divmod(int(s), 3600); m, sc = divmod(r, 60); out = []
    for n, f in ((h, ("час", "часа", "часов")), (m, ("минуту", "минуты", "минут")), (sc, ("секунду", "секунды", "секунд"))):
        if n:
            w = f[2] if 11 <= n % 100 <= 14 else f[0] if n % 10 == 1 else f[1] if 2 <= n % 10 <= 4 else f[2]
            out.append(f"{n} {w}")
    return " ".join(out) or "0 секунд"


def fmt_num(x):
    if isinstance(x, float):
        if x.is_integer() and abs(x) < 1e15: return str(int(x))
        return f"{x:.6g}".replace(".", ",")
    return str(x)


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos}


def calc(expr):
    """Безопасный калькулятор: понимает и «25 умножить на 4», и «15 процентов от 200». None — если не выражение."""
    e = expr.lower().replace(",", ".")
    if m := re.search(r"(\d+(?:\.\d+)?)\s*(?:%|процент\w*)\s*от\s*(\d+(?:\.\d+)?)", e):
        return fmt_num(float(m[1]) * float(m[2]) / 100)
    for a, b in (("умножить на", "*"), ("умножь на", "*"), ("помножить на", "*"), ("разделить на", "/"), ("поделить на", "/"),
                 ("делить на", "/"), ("в степени", "**"), ("в квадрате", "**2"), ("в кубе", "**3"), ("плюс", "+"),
                 ("минус", "-"), ("÷", "/"), ("^", "**"), (":", "/")):
        e = e.replace(a, b)
    e = re.sub(r"(?<=\d)\s*[хx×]\s*(?=[\d(])", "*", e).strip()
    if not re.fullmatch(r"[\d\s+\-*/().%]+", e): return None

    def ev(n):
        if isinstance(n, ast.Expression): return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)): return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            a, b = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Pow) and (abs(b) > 100 or abs(a) > 1e6): raise ValueError
            return _OPS[type(n.op)](a, b)
        if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS: return _OPS[type(n.op)](ev(n.operand))
        raise ValueError
    try: return fmt_num(ev(ast.parse(e, mode="eval")))
    except Exception: return None


def vk_of(n):
    n = n.strip().lower()
    if n in KEYS: return KEYS[n]
    n = RU2EN.get(n, n)
    return ord(n.upper()) if len(n) == 1 and n.isascii() and n.isalnum() else None


def key_combo(*vks, hold=0.03):
    u = ctypes.windll.user32
    for v in vks: u.keybd_event(v, 0, 1 if v in EXT_KEYS else 0, 0); time.sleep(hold)
    for v in reversed(vks): u.keybd_event(v, 0, (1 if v in EXT_KEYS else 0) | 2, 0); time.sleep(hold)


def mouse_pos():
    class P(ctypes.Structure): _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
    p = P(); ctypes.windll.user32.GetCursorPos(ctypes.byref(p)); return p.x, p.y


def mouse_move(x, y): ctypes.windll.user32.SetCursorPos(int(x), int(y))


def mouse_click(btn="left", n=1):
    dn, up = {"left": (2, 4), "right": (8, 16), "middle": (0x20, 0x40)}[btn]
    for _ in range(n):
        ctypes.windll.user32.mouse_event(dn, 0, 0, 0, 0); ctypes.windll.user32.mouse_event(up, 0, 0, 0, 0); time.sleep(0.06)


def mouse_wheel(d): ctypes.windll.user32.mouse_event(0x800, 0, 0, d & 0xFFFFFFFF, 0)


def screen_size(): return ctypes.windll.user32.GetSystemMetrics(0), ctypes.windll.user32.GetSystemMetrics(1)


def list_windows():
    """(окна этого стола, окна других рабочих столов). Windows помечает окна чужих столов как «cloaked» (значение 2)."""
    u, dwm = ctypes.windll.user32, ctypes.windll.dwmapi
    u.IsWindowVisible.argtypes = u.GetWindowTextLengthW.argtypes = [ctypes.c_void_p]
    u.GetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int]
    u.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
    dwm.DwmGetWindowAttribute.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint]
    here, other = [], []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(h, _):
        try:
            if not u.IsWindowVisible(h) or u.GetWindowTextLengthW(h) == 0 or u.GetWindowLongW(h, -20) & 0x80: return True
            buf = ctypes.create_unicode_buffer(256); u.GetWindowTextW(h, buf, 256)
            title = buf.value.strip()
            if not title or title in ("Program Manager", "Settings", "Параметры"): return True
            cl = ctypes.c_int(0); dwm.DwmGetWindowAttribute(h, 14, ctypes.byref(cl), 4)
            if cl.value == 0: here.append(title)
            elif cl.value == 2: other.append(title)
        except Exception: pass
        return True
    u.EnumWindows(cb, 0)
    return here, other


def read_file_text(p, limit=20000):
    p = Path(p); ext = p.suffix.lower()
    try:
        if ext in TEXT_EXT: return p.read_text("utf-8", errors="replace")[:limit]
        if ext == ".docx":
            x = zipfile.ZipFile(p).read("word/document.xml").decode("utf-8", "ignore")
            return re.sub(r"[ \t]+", " ", re.sub(r"<[^>]+>", "", x.replace("</w:p>", "\n")))[:limit]
        if ext == ".pdf":
            from pypdf import PdfReader
            return "\n".join((pg.extract_text() or "") for pg in PdfReader(str(p)).pages[:20])[:limit]
    except Exception: pass
    return None


def img_b64(path, side=1280):
    try:
        from PIL import Image
        im = Image.open(path); im.thumbnail((side, side))
        if im.mode != "RGB": im = im.convert("RGB")
        buf = io.BytesIO(); im.save(buf, "JPEG", quality=82); data, mime = buf.getvalue(), "image/jpeg"
    except Exception:
        data = Path(path).read_bytes(); mime = "image/png" if str(path).lower().endswith(".png") else "image/jpeg"
        if len(data) > 4_000_000: return None
    return f"data:{mime};base64," + base64.b64encode(data).decode()


def safe_name(s, default="новый"):
    return re.sub(r'[<>:"/\\|?*\n\r\t]', "", s).strip(" .")[:80] or default


def unique_path(p):
    p = Path(p); q, i = p, 2
    while q.exists(): q = p.with_name(f"{p.stem} ({i}){p.suffix}"); i += 1
    return q


def scan_start_menu():
    apps = {}
    for root in (os.path.expandvars(r"%ProgramData%\Microsoft\Windows\Start Menu\Programs"),
                 os.path.expandvars(r"%AppData%\Microsoft\Windows\Start Menu\Programs")):
        for d, _, files in os.walk(root):
            for f in files:
                if f.lower().endswith(".lnk"): apps[f[:-4].lower()] = os.path.join(d, f)
    return apps


def mic_names():
    try:
        return [MIC_DEFAULT] + sorted({d["name"] for d in sd.query_devices() if d["max_input_channels"] > 0})
    except Exception:
        return [MIC_DEFAULT]


def vtuple(s):
    return tuple(int(x) for x in re.findall(r"\d+", str(s))[:4]) or (0,)


def set_autostart(on):
    if os.name != "nt": return
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE) as k:
            if on:
                py = sys.executable.replace("python.exe", "pythonw.exe")
                cmd = f'"{sys.executable}"' if FROZEN else f'"{py}" "{SELF}"'
                winreg.SetValueEx(k, "Nova", 0, winreg.REG_SZ, cmd)
            else:
                try: winreg.DeleteValue(k, "Nova")
                except FileNotFoundError: pass
    except Exception: pass


_MUTEX = None


def single_instance(wait=0):
    """Не даём запустить вторую Нову (два микрофона и две озвучки — каша). wait — сколько ждать, пока закроется старая."""
    global _MUTEX
    if os.name != "nt": return True
    k, end = ctypes.windll.kernel32, time.time() + wait
    while True:
        h = k.CreateMutexW(None, False, "NovaAssistant_fundreamer365")
        if k.GetLastError() != 183: _MUTEX = h; return True
        k.CloseHandle(h)
        if time.time() >= end: return False
        time.sleep(0.3)


def dark_titlebar(win):
    if os.name != "nt": return
    try:
        hwnd, f = int(win.winId()), ctypes.windll.dwmapi.DwmSetWindowAttribute
        one = ctypes.c_int(1); f(hwnd, 20, ctypes.byref(one), 4); f(hwnd, 19, ctypes.byref(one), 4)     # тёмный заголовок
        col = ctypes.c_int(0x1a0d0b); f(hwnd, 35, ctypes.byref(col), 4); f(hwnd, 34, ctypes.byref(col), 4)   # цвет заголовка/рамки (Win11)
    except Exception: pass


class AIError(Exception):
    """Сервис ИИ ответил ошибкой (status: код HTTP)."""
    def __init__(self, status, body=""):
        super().__init__(f"HTTP {status}: {body}")
        self.status = status
        self.body = body


def log_err(where, ex):
    """Пишет ошибку в ~/.nova/nova.log, чтобы можно было понять, что пошло не так."""
    try:
        HOME.mkdir(parents=True, exist_ok=True)
        lf = HOME / "nova.log"
        try:
            if lf.exists() and lf.stat().st_size > 1_000_000:      # лог разросся: оставляем последние 200 КБ
                data = lf.read_bytes()[-200_000:]
                lf.write_bytes(data[data.find(b"\n") + 1:])
        except Exception: pass
        with open(HOME / "nova.log", "a", encoding="utf-8") as f:
            import traceback
            tb = "".join(traceback.format_tb(ex.__traceback__))[-700:] if getattr(ex, "__traceback__", None) else ""
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} [{where}] {type(ex).__name__}: {ex}\n{tb}")
    except Exception: pass


def ai_error_text(ex):
    code = getattr(ex, "status", 0)
    body = str(getattr(ex, "body", "") or "")[:200]
    if code == 401:
        return "ИИ не принял ключ (ошибка 401): он неверный или пустой. Вставь ключ целиком, без пробелов. " + body
    if code == 402:
        return "На этом ключе закончились лимиты (ошибка 402). Выбери в настройках другой сервис ИИ, например Groq. " + body
    if code == 403:
        return "Ключу нельзя пользоваться этим сервисом или моделью (ошибка 403). Попробуй другой сервис ИИ в настройках. " + body
    if code == 404:
        return "У выбранного сервиса нет такой модели (ошибка 404). Выбери сервис заново или поправь поле «Модель». " + body
    if code == 429: return "ИИ сейчас перегружен или лимит исчерпан. Попробуй через минуту."
    if code: return f"Сервис ИИ ответил ошибкой {code}. Подробности записаны в файл nova.log в папке .nova."
    if isinstance(ex, requests.exceptions.Timeout): return "ИИ слишком долго отвечает. Попробуй ещё раз."
    if isinstance(ex, requests.exceptions.ConnectionError):
        return "Не получилось подключиться к ИИ. Если выбран Ollama, она должна быть запущена, а модель скачана (кнопка в настройках). Иначе проверь интернет."
    return "Не смогла связаться с ИИ. Проверь интернет. Подробности записаны в файл nova.log. Команды вроде диагностики и запуска программ работают и без него."


def cleanup_old():
    """После обновления старый exe лежит рядом как *.old: удаляем, когда он закроется."""
    for _ in range(20):
        left = False
        for f in SELF.parent.glob(SELF.name + ".*.old"):
            try: f.unlink()
            except Exception: left = True
        if not left: return
        time.sleep(1.5)


# ---------- язык интерфейса, перевод ответов и английские команды ----------
UI_LANG = "ru"
EN_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
EN_MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def set_ui_lang(lang):
    global UI_LANG
    UI_LANG = "en" if lang == "en" else "ru"


def sys_lang():
    """'ru' для русскоязычной Windows (русский, украинский, белорусский, казахский), иначе 'en'."""
    try:
        lid = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
        return "ru" if lid in (0x19, 0x22, 0x23, 0x3F) else "en"
    except Exception:
        return "ru"


def en_dur(s):
    def f(m):
        n = int(m[1]); w = m[2]
        base = "hour" if w.startswith("час") else "minute" if w.startswith("мин") else "second"
        return f"{n} {base}{'' if n == 1 else 's'}"
    return re.sub(r"(\d+) (час\w*|минут\w*|секунд\w*)", f, s)


EN_EXACT = {
    "⬆ Обновить": "⬆ Update", "Говорить": "Speak", "Пропустить": "Skip", "Ты": "You",
    "Диалог без нажатий": "Hands-free conversation",
    "Напиши команду, вопрос или вставь фото (Ctrl+V)": "Type a command or a question, or paste a photo (Ctrl+V)",
    "Поиск по чату (Enter — дальше, Esc — закрыть)": "Search the chat (Enter — next, Esc — close)",
    "Нажми на шар и говори или пиши внизу": "Click the orb and speak, or type below",
    "Слушаю… (Esc — отмена)": "Listening… (Esc to cancel)", "Думаю…": "Thinking…",
    "Говорю… (Esc — пропустить)": "Speaking… (Esc to skip)",
    "Слушаю — имя говорить не нужно": "Listening — no need to say my name",
    "Скачиваю обновление…": "Downloading the update…", "Проверяю обновления…": "Checking for updates…",
    "Код скопирован": "Code copied", "Файл не найден": "File not found", "Чат сохранён": "Chat saved",
    "Открыть файл / папку": "Open file / folder", "Показать в папке": "Show in folder", "Копировать путь": "Copy path",
    "Копировать выделенное   Ctrl+C": "Copy selection   Ctrl+C", "Копировать последний ответ": "Copy last answer",
    "Выделить всё   Ctrl+A": "Select all   Ctrl+A", "Озвучить выделенное": "Read selection aloud",
    "Поиск по чату   Ctrl+F": "Search the chat   Ctrl+F", "Сохранить чат…": "Save chat…", "Очистить чат   Ctrl+L": "Clear chat   Ctrl+L",
    "Открыть": "Open", "Выход": "Quit", "Подтверждение": "Confirm", "Настройки": "Settings",
    # окно настроек
    "Озвучка": "Voice", "Микрофон и распознавание": "Microphone and recognition", "ИИ": "AI", "Интерфейс": "Interface",
    "Отклик на имя и диалог": "Wake name and conversation", "Фото, файлы и зрение": "Photos, files and vision",
    "Управление компьютером": "Computer control", "Автосохранение чата": "Chat autosave", "Обновления и запуск": "Updates and startup",
    "Данные": "Data",
    "Озвучивать ответы": "Speak the answers aloud", "Текст появляется синхронно со словами": "Text appears in sync with the words",
    "Темп, %": "Speed, %", "Тон, Гц": "Pitch, Hz", "Громкость, %": "Volume, %", "Проверить голос": "Test the voice",
    "Микрофон": "Microphone", "Язык речи": "Speech language",
    "Чувствительность (меньше = чувствительнее)": "Sensitivity (lower = more sensitive)",
    "Пауза до конца фразы, с": "Pause that ends a phrase, s", "Ждать начала речи, с": "Wait for speech to start, s",
    "Макс. длина записи, с": "Max recording length, s",
    "Отвечать через ИИ": "Answer with AI", "Запоминать факты обо мне автоматически": "Remember facts about me automatically",
    "Длина ответа": "Answer length", "Характер помощника": "Assistant personality",
    "Сервис ИИ (сам подставит адрес и модель)": "AI service (fills in the address and model)",
    "Модель": "Model", "API-ключ ИИ": "AI API key", "Адрес ИИ (пусто = по умолчанию)": "AI address (empty = default)",
    "Получить бесплатный ключ для этого сервиса": "Get a free key for this service", "Проверить ИИ": "Test the AI",
    "Сообщений в контексте": "Messages in context", "Таймаут ответа, с": "Answer timeout, s",
    "Имя помощника": "Assistant name", "Язык интерфейса / Interface language": "Interface language",
    "Город для погоды": "City for the weather", "Цвет шара": "Orb color", "Вид шара (скин)": "Orb style (skin)",
    "Тема окна (после перезапуска)": "Window theme (after restart)", "Перезапустить Нову": "Restart Nova",
    "Автокопирование выделенного текста": "Copy selected text automatically", "Закрытие окна сворачивает в трей": "Closing the window minimizes to the tray",
    "Глобальная горячая клавиша для голоса": "Global hotkey for voice", "Сочетание клавиш (после перезапуска)": "Key combination (after restart)",
    "Размер шрифта": "Font size", "Прозрачность окна, %": "Window opacity, %", "Поверх всех окон": "Always on top",
    "Отзываться на своё имя (микрофон слушает всегда)": "Respond to my name (the microphone is always listening)",
    "Другие варианты имени (через запятую)": "Other spellings of the name (comma-separated)",
    "Продолжать без имени после ответа, с (0 — выкл)": "Keep listening without the name after an answer, s (0 = off)",
    "Короткий сигнал, когда услышала своё имя": "Short beep when I hear my name",
    "Озвучивать ответы на напечатанное": "Speak answers to typed messages",
    "Распознавание речи идёт через сервис Google, поэтому при включённом отклике на имя звук с микрофона отправляется туда. Если это не нужно — выключи переключатель.":
        "Speech recognition runs through a Google service, so with the wake name on, microphone audio is sent there. If you don't want that, turn the switch off.",
    "ИИ может смотреть фото и экран": "AI can look at photos and the screen", "Размер фото для ИИ, px": "Photo size for AI, px",
    "Разрешить управление мышью и клавиатурой": "Allow mouse and keyboard control",
    "Разрешить закрывать программы, сон и выключение": "Allow closing programs, sleep and shutdown",
    "Разрешить команды терминала": "Allow terminal commands", "Спрашивать подтверждение у опасных действий": "Ask before dangerous actions",
    "Папка для создаваемых файлов": "Folder for created files", "Выбрать папку…": "Choose folder…",
    "Сохранять чат автоматически": "Save the chat automatically", "Показывать прошлый чат при запуске": "Show the previous chat on startup",
    "Папка автосохранения": "Autosave folder", "Формат файла": "File format", "Как часто, сек": "How often, sec",
    "Сколько файлов хранить": "How many files to keep", "Сохранить чат сейчас": "Save the chat now", "Открыть папку с чатами": "Open the chats folder",
    "Проверять обновления автоматически": "Check for updates automatically",
    "Устанавливать найденные обновления без вопросов": "Install found updates without asking",
    "Как часто проверять, ч": "How often to check, h", "Запускать Нову вместе с Windows": "Start Nova with Windows",
    "Проверить обновления сейчас": "Check for updates now", "Сохранить чат в файл…": "Save the chat to a file…",
    "Очистить историю диалога": "Clear the conversation history", "Очистить кэш озвучки": "Clear the voice cache", "Сбросить настройки": "Reset settings",
    "Голос выбирается в главном окне. Имя применится после перезапуска.": "The voice is chosen in the main window. A new name applies after restart.",
    # ответы
    "Готово.": "Done.", "Открываю.": "Opening.", "Показываю.": "Showing.", "Записала.": "Noted.", "Запомнила.": "Got it, I'll remember that.",
    "Слушаю.": "I'm listening.", "Не расслышала, повтори, пожалуйста.": "Sorry, I didn't catch that. Please say it again.",
    "Нет связи с сервисом распознавания речи.": "I can't reach the speech recognition service.",
    "ИИ отключён в настройках.": "AI is turned off in the settings.",
    "Привет! Так я звучу с текущими настройками.": "Hi! This is how I sound with the current settings.",
    "(голос недоступен — проверь интернет)": "(voice unavailable — check your internet)",
    "Хорошо, не обновляю.": "Okay, I won't update.", "Обновление уже идёт.": "An update is already in progress.",
    "Нет связи с GitHub.": "Can't reach GitHub.", "GitHub временно ограничил запросы — попробую позже.": "GitHub has temporarily limited requests — I'll try later.",
    "Хорошо, я на связи.": "Okay, I'm here.", "Всегда пожалуйста!": "You're welcome!",
    "Говорю быстрее.": "Speaking faster.", "Говорю медленнее.": "Speaking slower.", "Громче.": "Louder.", "Тише.": "Quieter.",
    "Озвучка выключена, отвечаю текстом.": "Voice is off, I'll reply with text.", "Озвучка включена.": "Voice is on.",
    "Открываю настройки.": "Opening the settings.", "Таймер сработал!": "Time's up!",
    "На сколько? Например: «таймер на 5 минут», «напомни через час позвонить маме» или «разбуди меня в 7:30».":
        "For how long? For example: “timer for 5 minutes”, “remind me in an hour to call mom” or “wake me at 7:30”.",
    "Максимум — сутки.": "The maximum is 24 hours.", "Активных таймеров нет.": "There are no active timers.",
    "Вот активные таймеры.": "Here are your active timers.", "Отменила.": "Cancelled.", "Таймеров и так нет.": "There are no timers anyway.",
    "Заметок пока нет.": "No notes yet.", "Заметки удалены.": "Notes deleted.", "Вот твои заметки.": "Here are your notes.",
    "Всё стёрла. Начинаем с чистого листа.": "Everything erased. A fresh start.", "Готово, забыла.": "Done, I forgot it.",
    "Вот что я о тебе знаю.": "Here's what I know about you.",
    "Пока почти ничего. Расскажи о себе или скажи «запомни, что…».": "Almost nothing yet. Tell me about yourself or say “remember that…”.",
    "Орёл.": "Heads.", "Решка.": "Tails.", "Буфер обмена пуст.": "The clipboard is empty.", "Ничего не выделено.": "Nothing is selected.",
    "Скопировала код.": "Code copied.", "Скопировала ответ.": "Answer copied.", "Кода пока не было.": "There's no code yet.",
    "Пока нечего копировать.": "Nothing to copy yet.", "Выбери, куда сохранить.": "Choose where to save it.",
    "Клик.": "Click.", "Правый клик.": "Right click.", "Двойной клик.": "Double click.", "Напечатала.": "Typed.", "Прокручиваю.": "Scrolling.",
    "Свернула всё.": "Minimized everything.", "Развернула.": "Maximized.", "Свернула.": "Minimized.", "Закрываю окно.": "Closing the window.",
    "Переключаю.": "Switching.", "Блокирую.": "Locking.", "Следующий.": "Next.", "Предыдущий.": "Previous.",
    "Создала новый рабочий стол.": "Created a new desktop.", "Показываю все столы.": "Showing all desktops.",
    "Папка создана.": "Folder created.", "Дописала.": "Appended.", "Вот содержимое файла.": "Here are the file's contents.",
    "Я пока ничего не создавала и не показывала.": "I haven't created or shown anything yet.",
    "Файл не открылся — возможно, его уже удалили.": "The file didn't open — maybe it was deleted.",
    "Не получилось узнать погоду — проверь интернет.": "Couldn't get the weather — check your internet.",
    "Не получилось узнать курс — проверь интернет.": "Couldn't get the exchange rate — check your internet.",
    "Интернета нет или он очень нестабильный.": "There's no internet, or it's very unstable.",
    "Не вижу, что сейчас играет: нужен открытый Spotify или вкладка YouTube.": "I can't tell what's playing: I need Spotify open or a YouTube tab.",
    "Мелкие улучшения и исправления": "Minor improvements and fixes",
    "Проверяю ИИ…": "Testing the AI…",
    "Плагины": "Plugins", "Плагинов пока нет.": "No plugins yet.", "Инструкция для разработчиков плагинов": "Plugin developer guide",
    "Автор": "Author", "Удалить": "Remove", "Плагин": "Plugin", "Плагин установлен": "Plugin installed", "Выбрать плагин": "Choose a plugin",
    "✅ Официальный плагин": "✅ Official plugin", "⛔ Без подписи": "⛔ Unsigned", "⛔ Подпись не сходится": "⛔ Signature mismatch",
    "проверен автором Новы": "verified by the author of Nova", "заявлено разработчиком, не проверено": "claimed by the developer, not verified",
    "Заявленные права": "Declared permissions", "Работает": "Running", "Выключен": "Turned off",
    "⬇ Перетащи сюда файл плагина (.novaplugin)\nили нажми, чтобы выбрать": "⬇ Drop a plugin file (.novaplugin) here\nor click to choose",
    "Pro (подписка на Boosty)": "Pro (Boosty subscription)", "Ключ Pro (из поста для подписчиков)": "Pro key (from the subscribers post)",
    "Проверить ключ": "Check the key", "Оформить подписку на Boosty": "Subscribe on Boosty",
    "Писать мне в Telegram, когда Нова запускается": "Message me on Telegram when Nova starts",
    "Telegram: управление из любой точки": "Telegram: control from anywhere",
    "Включить управление через Telegram-бота": "Turn on control through a Telegram bot",
    "Токен бота (из @BotFather)": "Bot token (from @BotFather)", "Подключить Telegram (показать код)": "Connect Telegram (show the code)",
    "Подключение Telegram": "Connect Telegram", "Забыть владельца (отвязать)": "Forget the owner (unlink)",
    "Пульт на телефоне": "Phone remote", "Включить пульт (только в домашней сети Wi-Fi)": "Turn on the remote (home Wi-Fi only)",
    "Порт пульта (после перезапуска)": "Remote port (after restart)", "Показать код подключения": "Show the pairing code",
    "Подключение телефона": "Connect a phone", "Отозвать": "Revoke",
    "Подключённых телефонов пока нет.": "No phones connected yet.", "Подключённые телефоны:": "Connected phones:",
    "Сначала включи пульт переключателем выше": "Turn the remote on with the switch above first",
    "Устройство отключено": "Device disconnected",
    "Скачать модель для Ollama (на этом компьютере)": "Download the model for Ollama (on this computer)",
    "Я ещё занята ответом — повтори через секунду": "I'm still answering — try again in a second",
}
_EN_SUB_SRC = [
    (r"^Привет((?:, .+?)?)! Спроси что угодно или скажи «что ты умеешь»\.", r"Hi\1! Ask me anything or say “what can you do”."),
    (r"^Жду обращения: скажи «(.+?)…»\s+\(или пиши внизу\)", r"Waiting for you: say “\1…” (or type below)"),
    (r"^Отзываться на имя «(.+?)»", r"Respond to the name “\1”"),
    (r"^⬆ Обновить до (.+)", r"⬆ Update to \1"),
    (r"Доступно обновление (\S+) → (\S+)\. Нажми «⬆ Обновить» вверху или скажи «обнови себя»\.",
     r"Update available: \1 → \2. Click “⬆ Update” at the top or say “update yourself”."),
    (r"^Обновить Нову (\S+) → (\S+)\?\nПриложение перезапустится\.", r"Update Nova \1 → \2?\nThe app will restart."),
    (r"^У тебя последняя версия — (.+)\.", r"You have the latest version — \1."),
    (r"^Моя версия (.+)\.", r"My version is \1."),
    (r"^Есть обновление до версии (\S+)\. Скажи «обнови себя», и я поставлю\.", r"An update to version \1 is available. Say “update yourself” and I'll install it."),
    (r"^\*\*Что нового в версии (.+?)\*\*", r"**What's new in version \1**"),
    (r"^Максимум (\d+) фото и (\d+) файлов — лишнее пропущено", r"Maximum \1 photos and \2 files — the extra ones were skipped"),
    (r"^Версия (.+?) · репозиторий (.+?) · (exe|скрипт)", lambda m: f"Version {m[1]} · repository {m[2]} · {'script' if m[3] == 'скрипт' else 'exe'}"),
    (r"^Открываю (.+)\.", r"Opening \1."),
    (r"^Запускаю (.+)\.", r"Launching \1."),
    (r"^Не нашла программу «(.+?)»\. Могу поискать в Google — скажи «найди (.+?)»\.", r"I couldn't find the app “\1”. I can search Google — say “search for \2”."),
    (r"^Ищу в Spotify: (.+)\.", r"Searching Spotify for: \1."),
    (r"^Ищу: (.+)\.", r"Searching for: \1."),
    (r"^Включаю: (.+)\.", r"Playing: \1."),
    (r"^Сейчас играет в Spotify: (.+)\.", r"Now playing on Spotify: \1."),
    (r"^На YouTube: (.+)\.", r"On YouTube: \1."),
    (r"^Сейчас (\d\d:\d\d)\.", r"It's \1."),
    (r"^Сегодня (\S+), (\d+) (\S+)\.",
     lambda m: f"Today is {EN_DAYS[DAYS.index(m[1])] if m[1] in DAYS else m[1]}, {EN_MONTHS[MONTHS.index(m[3])] if m[3] in MONTHS else m[3]} {m[2]}."),
    (r"^Таймер на (.+) запущен\.", lambda m: f"Timer set for {en_dur(m[1])}."),
    (r"^Напомню (.+) через (.+)\.", lambda m: f"Reminder set: {m[1]} in {en_dur(m[2])}."),
    (r"^Поставила будильник на (.+)\.", r"Alarm set for \1."),
    (r"^Напоминаю: (.+)\.", r"Reminder: \1."),
    (r"осталось ([^\n]+)", lambda m: "time left: " + en_dur(m[1])),
    (r"^- Таймер:", "- Timer:"),
    (r"^Получается (.+)\.", r"That's \1."),
    (r"^(.+): (.+), (.+), ощущается как (.+)\.$", r"\1: \2, \3, feels like \4."),
    (r"^Не нашла город «(.+?)»\.", r"I couldn't find the city “\1”."),
    (r"\*\*Ветер:\*\*", "**Wind:**"), (r"\*\*Влажность:\*\*", "**Humidity:**"),
    (r" километров в час", " km/h"), (r" метров в секунду", " m/s"),
    (r"^Сейчас один (\S+) стоит примерно (.+) рубля\.", r"One \1 is about \2 rubles right now."),
    (r"^Приятно познакомиться, (.+)! Запомнила\.", r"Nice to meet you, \1! I'll remember that."),
    (r"^Выпало (\d+)\.", r"You got \1."),
    (r"^Выбираю: (.+)\.", r"I pick: \1."),
    (r"^Нажала (.+)\.", r"Pressed \1."),
    (r"^Перехожу на стол (\d+)\.", r"Switching to desktop \1."),
    (r"^Громкость (\d+)\.", r"Volume \1."),
    (r"^Курсор в точке (\d+), (\d+)\.", r"The cursor is at \1, \2."),
    (r"^Скриншот сделан\. Он уже в буфере обмена — вставляй через Ctrl\+V\.", "Screenshot taken. It's already in the clipboard — paste with Ctrl+V."),
    (r"^Скриншот сделан\. Он сохранён в файл\.", "Screenshot taken. It's saved to a file."),
    (r"Клик по пути открывает файл, правая кнопка — показать в папке\.", "Click the path to open the file, right-click to show it in the folder."),
    (r"^Готово, создала файл (.+?)\. Лежит здесь: (.+)\.", r"Done, I created the file \1. It's in: \2."),
    (r"^Готово, создала (\d+) файла\. Лежит здесь: (.+)\.", r"Done, I created \1 files. They're in: \2."),
    (r"^Файл (.+) создан\.", r"File \1 created."),
    (r"^Сохранила в (.+)\.", r"Saved to \1."),
    (r"^Нашла: (\d+)\.", r"Found: \1."),
    (r"^Файл «(.+?)» не нашла\.", r"I couldn't find the file “\1”."),
    (r"^Процессор загружен на (\d+) процентов, память занята на (\d+), на диске свободно (\d+) гигабайт\.",
     r"The CPU is at \1 percent, memory is \2 percent used, and \3 gigabytes are free on the disk."),
    (r" Больше всего памяти ест (.+)\.", r" The biggest memory user is \1."),
    (r" Нагрузка высокая, стоит закрыть лишнее\.", " The load is high, consider closing something."),
    (r"\*\*Процессор:\*\* (\d+) ядер / (\d+) потоков, загрузка (\d+)%", r"**CPU:** \1 cores / \2 threads, \3% load"),
    (r"\*\*Память:\*\* (.+?) из (.+?) ГБ", r"**Memory:** \1 of \2 GB"),
    (r"\*\*Диск:\*\* свободно (\d+) из (\d+) ГБ", r"**Disk:** \1 of \2 GB free"),
    (r"\*\*Видеокарта:\*\*", "**GPU:**"), (r"\*\*Батарея:\*\*", "**Battery:**"), (r" \(заряжается\)", " (charging)"),
    (r"\*\*Без перезагрузки:\*\* (.+) ч", r"**Uptime:** \1 h"), (r"\*\*Больше всего памяти:\*\*", "**Top memory users:**"),
    (r"^Микрофон недоступен: (.+)", r"Microphone unavailable: \1"), (r"^Ошибка: (.+)", r"Error: \1"),
    (r"^ИИ работает\. Ответ: (.+)", r"The AI works. Answer: \1"),
    (r"^ИИ не принял ключ \(ошибка 401\): он неверный или пустой\. Вставь ключ целиком, без пробелов\.", "The AI didn't accept the key (error 401): it's wrong or empty. Paste the whole key, without spaces."),
    (r"^На этом ключе закончились лимиты \(ошибка 402\)\. Выбери в настройках другой сервис ИИ, например Groq\.", "This key is out of quota (error 402). Pick another AI service in the settings, for example Groq."),
    (r"^Ключу нельзя пользоваться этим сервисом или моделью \(ошибка 403\)\. Попробуй другой сервис ИИ в настройках\.", "This key can't be used with this service or model (error 403). Try another AI service in the settings."),
    (r"^У выбранного сервиса нет такой модели \(ошибка 404\)\. Выбери сервис заново или поправь поле «Модель»\.", "The selected service has no such model (error 404). Choose the service again or fix the “Model” field."),
    (r"^ИИ сейчас перегружен или лимит исчерпан\. Попробуй через минуту\.", "The AI is overloaded or the limit is used up. Try again in a minute."),
    (r"^Сервис ИИ ответил ошибкой (\d+)\. Подробности записаны в файл nova\.log в папке \.nova\.", r"The AI service returned error \1. Details are in nova.log in the .nova folder."),
    (r"^Не смогла связаться с ИИ\. Проверь интернет\. Подробности записаны в файл nova\.log\. Команды вроде диагностики и запуска программ работают и без него\.",
     "I couldn't reach the AI. Check your internet. Details are in nova.log. Commands like diagnostics and launching apps work without it."),
    (r"^ИИ слишком долго отвечает\. Попробуй ещё раз\.", "The AI is taking too long to answer. Try again."),
    (r"^ИИ не принял ключ", "The AI didn't accept the key"),
]
EN_SUB = [(re.compile(p, re.S | re.M), r) for p, r in _EN_SUB_SRC]


def tr(s):
    """Перевод строки интерфейса на английский (если выбран английский). Незнакомые строки остаются как есть."""
    if UI_LANG != "en" or not isinstance(s, str) or not s.strip():
        return s
    hit = EN_EXACT.get(s.strip())
    if hit is not None:
        return s[:len(s) - len(s.lstrip())] + hit + s[len(s.rstrip()):]
    for rx, rep in EN_SUB:
        s = rx.sub(rep, s)
    return s


def retranslate(root):
    """Переводит готовые виджеты окна (надписи, кнопки, подсказки в полях)."""
    if UI_LANG != "en":
        return
    try:
        for w in root.findChildren(QWidget):
            try:
                if isinstance(w, (QLabel, QPushButton)) and w.text():
                    w.setText(tr(w.text()))
                if isinstance(w, QLineEdit) and w.placeholderText():
                    w.setPlaceholderText(tr(w.placeholderText()))
            except Exception:
                pass
        root.setWindowTitle(tr(root.windowTitle()))
    except Exception:
        pass


EN_APPS = {"notepad": "блокнот", "calculator": "калькулятор", "file explorer": "проводник", "explorer": "проводник",
           "task manager": "диспетчер задач", "paint": "пэйнт", "settings": "настройки", "windows settings": "настройки",
           "terminal": "терминал", "command prompt": "командную строку", "google": "гугл", "gmail": "почту", "mail": "почту",
           "maps": "карты", "github": "гитхаб", "twitch": "твич", "vk": "вк"}
_FOLDERS = {"downloads": "загрузки", "documents": "документы", "desktop": "рабочий стол", "pictures": "картинки",
            "music": "музыку", "videos": "видео"}
_UNITS = r"(seconds?|secs?|minutes?|mins?|hours?|hrs?)"


def _ru_unit(n, u):
    u = u.lower()
    return f"{n} " + ("секунд" if u.startswith("s") else "минут" if u.startswith("m") else "часов")


def _en_calc(expr):
    e = expr.lower()
    for a, b in (("multiplied by", "умножить на"), ("times", "умножить на"), ("divided by", "разделить на"), ("plus", "плюс"),
                 ("minus", "минус"), ("percent of", "процентов от"), ("to the power of", "в степени"), ("squared", "в квадрате"),
                 ("cubed", "в кубе"), ("over", "разделить на")):
        e = e.replace(a, b)
    return "посчитай " + e if calc(e) is not None else None


_EN_CMD_SRC = [
    (r"(?:what can you do|what are your commands|help(?: me)?|commands)", lambda m: "__help__"),
    (r"(?:what(?:'s| is) the time|what time is it|tell me the time|current time)", lambda m: "который час"),
    (r"(?:what(?:'s| is) (?:the )?(?:date|day)(?: today)?|what day is it(?: today)?|today'?s date)", lambda m: "какое сегодня число"),
    (r"(?:what(?:'s| is) )?(?:the )?weather(?: like)?(?: (?:in|for|at) (.+?))?(?: today| now| right now)?",
     lambda m: "погода" + (f" в {m[1]}" if m[1] else "")),
    (r"(?:set |start |make )?(?:a |an )?(?:timer|alarm)(?: for| of)? (\d+(?:\.\d+)?) ?" + _UNITS, lambda m: "таймер на " + _ru_unit(m[1], m[2])),
    (r"remind me (?:in|after) (\d+(?:\.\d+)?) ?" + _UNITS + r"(?: to| that)? (.+)", lambda m: f"напомни через {_ru_unit(m[1], m[2])} {m[3]}"),
    (r"(?:wake me|set an alarm)(?: up)? at (\d{1,2})[: .](\d{2})", lambda m: f"разбуди меня в {m[1]}:{m[2]}"),
    (r"(?:cancel|stop|delete|clear)(?: all)?(?: my)? (?:timers?|reminders?)", lambda m: "отмени все таймеры"),
    (r"(?:what|which|show|list)\b.*\b(?:timers?|reminders?)\b.*", lambda m: "какие у меня таймеры"),
    (r"(?:take |make |grab )?(?:a )?screenshot|capture (?:the |my )?screen", lambda m: "сделай скриншот"),
    (r"(?:what(?:'s| is) on my screen|what do you see|look at (?:my )?screen|describe (?:my )?screen)", lambda m: "что у меня на экране"),
    (r"(?:which|what) (?:windows|apps|programs) are open", lambda m: "какие окна открыты"),
    (r"(?:stop|cancel|never ?mind|enough)", lambda m: "стоп"),
    (r"(?:thanks|thank you)(?: a lot| so much)?", lambda m: "спасибо"),
    (r"(?:what(?:'s| is) (?:this song|playing|this track|the song)|what song is this|now playing|what(?:'s| is) playing now)", lambda m: "что играет"),
    (r"(?:(?:pause|resume|continue|stop)(?: the)? (?:music|song|track|video|playback))|pause|resume|continue|play", lambda m: "пауза"),
    (r"(?:previous|last|go back)(?: track| song)?|play (?:the )?previous(?: track| song)?", lambda m: "предыдущий трек"),
    (r"(?:next|skip)(?: the| this)?(?: track| song)?", lambda m: "следующий трек"),
    (r"play (.+?) (?:on|in|with) spotify", lambda m: f"включи {m[1]} в спотифай"),
    (r"spotify[, ]+(?:play|search(?: for)?) (.+)", lambda m: f"включи {m[1]} в спотифай"),
    (r"play (.+?) (?:on|in) youtube(?: music)?", lambda m: f"включи {m[1]} на ютубе"),
    (r"play (?:some )?music(?: (?:by|from|like|called))? ?(.*)", lambda m: "включи музыку " + m[1]),
    (r"play (.+)", lambda m: "включи музыку " + m[1]),
    (r"computer volume (up|down)|(?:turn )?(?:the )?(?:system|computer) volume (up|down)",
     lambda m: "компьютер " + ("громче" if "up" in (m[1] or m[2]) else "тише")),
    (r"(?:mute|silence) (?:the )?(?:computer|pc|sound)", lambda m: "заглуши компьютер"),
    (r"set (?:the )?(?:computer|system) volume to (\d+)", lambda m: f"громкость компьютера на {m[1]}"),
    (r"(?:volume up|louder|turn it up)", lambda m: "громче"),
    (r"(?:volume down|quieter|turn it down)", lambda m: "тише"),
    (r"speak (faster|slower)", lambda m: "говори " + ("быстрее" if m[1] == "faster" else "медленнее")),
    (r"(?:turn |switch )?(off|on) (?:your |the )?voice", lambda m: ("выключи" if m[1] == "off" else "включи") + " озвучку"),
    (r"(?:open )?nova(?:'s)? settings", lambda m: "настройки нова"),
    (r"check (?:for )?updates?|any updates|is there an update", lambda m: "проверь обновления"),
    (r"update (?:yourself|nova)", lambda m: "обнови себя"),
    (r"what version are you|(?:what(?:'s| is) )?your version", lambda m: "какая у тебя версия"),
    (r"(?:what(?:'s| is)|how much is|calculate|compute)\s+(.*\d.*)", lambda m: _en_calc(m[1])),
    (r"roll (?:a )?(?:dice|die)", lambda m: "брось кубик"),
    (r"flip (?:a )?coin", lambda m: "подбрось монету"),
    (r"(?:give me a )?random number(?: between (\d+) and (\d+))?", lambda m: "случайное число" + (f" от {m[1]} до {m[2]}" if m[1] else "")),
    (r"(?:choose|pick) (?:between )?(.+?) or (.+)", lambda m: f"выбери {m[1]} или {m[2]}"),
    (r"(?:take|make|write|add)(?: a)? note(?::| that)? (.+)|note (.+)", lambda m: "запиши заметку " + (m[1] or m[2])),
    (r"(?:show|read|list)(?: me)?(?: my)? notes", lambda m: "покажи заметки"),
    (r"(?:delete|clear)(?: all)?(?: my)? notes", lambda m: "удали заметки"),
    (r"remember (?:that )?(.+)", lambda m: "запомни, что " + m[1]),
    (r"my name is (\w+)", lambda m: "меня зовут " + m[1]),
    (r"what do you know about me", lambda m: "что ты обо мне знаешь"),
    (r"forget (?:everything|all)", lambda m: "забудь всё"),
    (r"(?:check|test) (?:my )?(?:computer|pc)|diagnostics|pc status|why is my (?:pc|computer) slow", lambda m: "проверь компьютер"),
    (r"check (?:my )?internet|am i online|ping", lambda m: "проверь интернет"),
    (r"what(?:'s| is) my ip(?: address)?", lambda m: "какой у меня ip"),
    (r"lock (?:the |my )?(?:computer|pc|screen)", lambda m: "заблокируй компьютер"),
    (r"(?:minimi[sz]e (?:all|everything)|show (?:the )?desktop)", lambda m: "сверни все окна"),
    (r"close (?:this |the )?window", lambda m: "закрой окно"),
    (r"minimi[sz]e (?:this |the )?window", lambda m: "сверни окно"),
    (r"(?:maximi[sz]e|fullscreen)(?: (?:this |the )?window)?", lambda m: "разверни окно"),
    (r"(?:new|create(?: a)?(?: new)?) (?:virtual )?desktop", lambda m: "новый рабочий стол"),
    (r"(?:next|right) desktop", lambda m: "следующий рабочий стол"),
    (r"(?:previous|left) desktop", lambda m: "предыдущий рабочий стол"),
    (r"desktop (\d)", lambda m: f"рабочий стол {m[1]}"),
    (r"restart (?:the |my )?(?:computer|pc)", lambda m: "перезагрузи компьютер"),
    (r"(?:shut ?down|turn off) (?:the |my )?(?:computer|pc)(?: in (\d+) (minutes?|hours?))?",
     lambda m: "выключи компьютер" + (f" через {m[1]} {'часов' if m[2].startswith('h') else 'минут'}" if m[1] else "")),
    (r"(?:cancel|abort) (?:the )?shut ?down", lambda m: "отмени выключение"),
    (r"sleep(?: mode)?|put (?:the |my )?(?:computer|pc) to sleep", lambda m: "спящий режим"),
    (r"empty (?:the )?recycle bin", lambda m: "очисти корзину"),
    (r"brightness (?:to )?(\d+)", lambda m: f"яркость {m[1]}"),
    (r"(?:right[- ]click)", lambda m: "правый клик"),
    (r"(?:double[- ]click)", lambda m: "двойной клик"),
    (r"click", lambda m: "кликни"),
    (r"scroll (up|down)(?: (\d+))?", lambda m: "прокрути " + ("вверх" if m[1] == "up" else "вниз") + (f" на {m[2]}" if m[2] else "")),
    (r"type (.+)", lambda m: "напечатай " + m[1]),
    (r"press (.+)", lambda m: "нажми " + m[1]),
    (r"read (?:the )?clipboard", lambda m: "прочитай буфер"),
    (r"read (?:the )?(?:selected(?: text)?|selection)", lambda m: "прочитай выделенное"),
    (r"(summari[sz]e|explain|translate|fix|improve|shorten) (?:the )?(clipboard|selected(?: text)?|selection)",
     lambda m: {"summarize": "перескажи", "summarise": "перескажи", "explain": "объясни", "translate": "переведи", "fix": "исправь",
                "improve": "улучши", "shorten": "сократи"}[m[1].lower()] + (" буфер" if m[2].lower() == "clipboard" else " выделенное")),
    (r"copy (?:the )?(?:last )?code", lambda m: "скопируй код"),
    (r"copy (?:the )?(?:last )?(?:answer|reply)", lambda m: "скопируй ответ"),
    (r"save (?:the )?chat", lambda m: "сохрани чат"),
    (r"clear (?:the )?chat", lambda m: "очисти чат"),
    (r"create (?:a )?folder (?:called |named )?(.+)", lambda m: "создай папку " + m[1]),
    (r"make (?:me )?(?:a )?(pdf|word|docx|text|txt|html|csv)(?: file| document)? (?:about|on) (.+)",
     lambda m: f"создай {m[1]} файл про {m[2]}"),
    (r"create (?:a )?(?:text )?file (?:called |named )?(.+?)(?: with (?:the )?text (.+))?",
     lambda m: "создай файл " + m[1] + (f" с текстом {m[2]}" if m[2] else "")),
    (r"find (?:my )?file (.+)", lambda m: "найди файл " + m[1]),
    (r"read (?:the )?file (.+)", lambda m: "прочитай файл " + m[1]),
    (r"open (?:the )?file (.+)", lambda m: "открой файл " + m[1]),
    (r"show (?:it|the file) in (?:the )?folder", lambda m: "покажи в папке"),
    (r"create (?:a )?(?:scenario|macro) (.+?): (.+)", lambda m: f"создай сценарий {m[1]}: {m[2]}"),
    (r"(?:run|start) (?:the )?(?:scenario|macro) (.+)", lambda m: "выполни сценарий " + m[1]),
    (r"(?:search(?: for)?|google|look up|find)\s+(.+)", lambda m: "найди " + m[1]),
    (r"(?:open|launch|start|run|go to)\s+(?:my\s+)?(downloads|documents|desktop|pictures|music|videos)(?: folder)?",
     lambda m: "открой " + _FOLDERS[m[1].lower()]),
    (r"(?:close|quit|exit|kill|terminate)\s+(?:the\s+)?(?:app\s+|program\s+)?(.+)", lambda m: "закрой " + EN_APPS.get(m[1].lower(), m[1])),
    (r"(?:open|launch|start|run|go to)\s+(?:the\s+)?(.+)", lambda m: "открой " + EN_APPS.get(m[1].lower(), m[1])),
]
EN_CMD = [(re.compile(p, re.I | re.S), f) for p, f in _EN_CMD_SRC]

EN_HELP = ("I can check your computer, open apps and websites, search Google, play music, remember things about you and answer questions like an AI.",
           "- **Apps and sites:** “open chrome”, “open youtube”, “close discord”\n"
           "- **Search and music:** “search for …”, “play music …”, “play … on spotify”, “pause”, “next track”, “what's playing”\n"
           "- **Timers:** “timer for 5 minutes”, “remind me in an hour to call mom”, “wake me at 7:30”\n"
           "- **Notes and memory:** “take a note …”, “show my notes”, “remember that …”, “forget everything”\n"
           "- **Useful:** “what is 25 times 4”, “weather in Paris”, “roll a dice”, “take a screenshot”, “what's on my screen”\n"
           "- **Computer:** “check my computer”, “lock the computer”, “minimize all”, “close window”, “computer volume up”\n"
           "- **Voice:** “speak faster”, “volume up”, “turn off voice”\n"
           "- **Updates:** “check for updates”, “update yourself”, “what version are you”\n"
           "- **Everything else:** just ask, like with any AI")


def en_to_ru(raw):
    """Английская команда → русская (дальше её понимают обычные обработчики). Если не команда, возвращает текст как есть."""
    t = re.sub(r"^\s*(?:hey,?\s+|ok,?\s+)?nova[,:!]?\s+", "", raw.strip(), flags=re.I).strip(" .!?,")
    if not t:
        return raw
    for rx, fn in EN_CMD:
        m = rx.fullmatch(t)
        if m:
            r = fn(m)
            if r:
                return r
    return raw


def proc_windows():
    """[(заголовок, имя exe)] видимых окон: нужно, чтобы понять, что играет в Spotify или на YouTube."""
    out = []
    try:
        u = ctypes.windll.user32
        u.IsWindowVisible.argtypes = u.GetWindowTextLengthW.argtypes = [ctypes.c_void_p]
        u.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
        u.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]

        @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        def cb(h, _):
            try:
                if u.IsWindowVisible(h) and u.GetWindowTextLengthW(h):
                    buf = ctypes.create_unicode_buffer(300); u.GetWindowTextW(h, buf, 300)
                    pid = ctypes.c_ulong(0); u.GetWindowThreadProcessId(h, ctypes.byref(pid))
                    out.append((buf.value, psutil.Process(pid.value).name()))
            except Exception:
                pass
            return True
        u.EnumWindows(cb, 0)
    except Exception:
        pass
    return out


def recognize_pcm(audio, lang):
    """Распознавание через тот же сервис Google, но без flac.exe: отправляем «сырой» звук (PCM 16 бит)."""
    try:
        r = requests.post("http://www.google.com/speech-api/v2/recognize",
                          params={"client": "chromium", "lang": lang, "key": "AIzaSyBOti4mM-6x9WDnZIjIeyEU21OpBXqWBgw", "pFilter": 0},
                          headers={"Content-Type": f"audio/l16; rate={audio.sample_rate}"}, data=audio.frame_data, timeout=15)
    except requests.RequestException as ex:
        raise sr.RequestError(str(ex))
    if r.status_code != 200:
        raise sr.RequestError(f"HTTP {r.status_code}")
    for line in r.text.split("\n"):
        if not line.strip(): continue
        try: res = json.loads(line).get("result", [])
        except ValueError: continue
        if res and res[0].get("alternative"):
            alts = res[0]["alternative"]
            best = max(alts, key=lambda a: a.get("confidence", 0)) if any("confidence" in a for a in alts) else alts[0]
            if best.get("transcript"): return best["transcript"]
    raise sr.UnknownValueError()


class _KBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", ctypes.c_ushort), ("wScan", ctypes.c_ushort), ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong), ("dwExtraInfo", ctypes.c_size_t)]


class _MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("mouseData", ctypes.c_ulong), ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong), ("dwExtraInfo", ctypes.c_size_t)]


class _INPUT_U(ctypes.Union):
    _fields_ = [("ki", _KBDINPUT), ("mi", _MOUSEINPUT)]


class _INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("u", _INPUT_U)]


def send_text(s):
    """Печатает текст «как с клавиатуры» (Unicode), не трогая буфер обмена."""
    u = ctypes.windll.user32
    u.SendInput.argtypes = [ctypes.c_uint, ctypes.POINTER(_INPUT), ctypes.c_int]
    u.SendInput.restype = ctypes.c_uint
    events = []

    def key(vk=0, scan=0, flags=0):
        i = _INPUT(); i.type = 1; i.u.ki = _KBDINPUT(vk, scan, flags, 0, 0); events.append(i)
    for ch in s.replace("\r\n", "\n").replace("\r", "\n"):
        if ch == "\n":
            key(vk=0x0D); key(vk=0x0D, flags=0x2)
            continue
        data = ch.encode("utf-16-le")
        for k in range(0, len(data), 2):
            unit = data[k] | (data[k + 1] << 8)
            key(scan=unit, flags=0x4); key(scan=unit, flags=0x4 | 0x2)
    for a in range(0, len(events), 100):
        chunk = events[a:a + 100]
        u.SendInput(len(chunk), (_INPUT * len(chunk))(*chunk), ctypes.sizeof(_INPUT))
        time.sleep(0.01)


class _BLOB(ctypes.Structure):
    _fields_ = [("cbData", ctypes.c_ulong), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _mk_blob(data):
    buf = ctypes.create_string_buffer(data, len(data))
    return _BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), buf


def _dpapi(data, protect):
    c32, k32 = ctypes.windll.crypt32, ctypes.windll.kernel32
    k32.LocalFree.argtypes = [ctypes.c_void_p]; k32.LocalFree.restype = ctypes.c_void_p
    fn = c32.CryptProtectData if protect else c32.CryptUnprotectData
    fn.argtypes = [ctypes.POINTER(_BLOB), ctypes.c_wchar_p if protect else ctypes.c_void_p, ctypes.POINTER(_BLOB),
                   ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(_BLOB)]
    fn.restype = ctypes.c_int
    blob_in, keep = _mk_blob(data); blob_out = _BLOB()
    ok = fn(ctypes.byref(blob_in), "Nova" if protect else None, None, None, None, 0, ctypes.byref(blob_out))
    if not ok: return None
    res = ctypes.string_at(blob_out.pbData, blob_out.cbData)
    k32.LocalFree(ctypes.cast(blob_out.pbData, ctypes.c_void_p))
    return res


def dpapi_protect(text):
    """Шифрует строку средствами Windows (привязано к твоей учётной записи). Если не вышло, вернёт строку как есть."""
    if os.name != "nt" or not text or text.startswith("dpapi:"): return text
    try:
        res = _dpapi(text.encode("utf-8"), True)
        return "dpapi:" + base64.b64encode(res).decode("ascii") if res else text
    except Exception as ex:
        log_err("dpapi-protect", ex); return text


def dpapi_unprotect(text):
    """Расшифровывает строку с префиксом dpapi:. Обычный (старый) ключ возвращается как есть."""
    if not text or not text.startswith("dpapi:"): return text
    try:
        res = _dpapi(base64.b64decode(text[6:]), False)
        return res.decode("utf-8") if res else ""
    except Exception as ex:
        log_err("dpapi-unprotect", ex); return ""


import hmac, secrets, socket, ipaddress
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

_TL = threading.local()       # метка «команда пришла с пульта»: для неё подтверждения нельзя отключить
REMOTE_DENY = re.compile(r"выполни\s+команду|запусти\s+команду|выключи\s+(?:компьютер|пк)|перезагрузи|очисти\s+корзину|"
                         r"выйди\s+из\s+(?:системы|учётки|учетки)|спящий\s+режим|усыпи|режим\s+сна|shut\s?down|"
                         r"restart\s+(?:the\s+|my\s+)?(?:computer|pc)|run\s+command", re.I)


def lan_ip():
    """Адрес этого компьютера в домашней сети (без отправки данных в интернет)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(("10.255.255.255", 1)); ip = s.getsockname()[0]; s.close()
        return ip
    except Exception:
        return "127.0.0.1"


REMOTE_HTML = r"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover,user-scalable=no">
<meta name="theme-color" content="#0b0d1a"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes">
<link rel="manifest" href="/manifest.json"><title>Нова: пульт</title>
<style>
:root{--bg:#0b0d1a;--panel:#151932;--card:#1f2547;--text:#eceeff;--mute:#8d94c6;--pink:#ff6b8b;--vio:#7c5cff;--cyan:#38e1e6;color-scheme:dark}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;background:var(--bg);color:var(--text);font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;font-size:16px;overscroll-behavior:none}
body{background:radial-gradient(900px 420px at 50% -120px,#1d2250 0,transparent 70%),var(--bg);min-height:100vh}
[hidden]{display:none!important}
#net{position:sticky;top:0;z-index:20;background:#b3261e;color:#fff;padding:10px 14px;text-align:center;font-size:14px;display:flex;gap:10px;align-items:center;justify-content:center;flex-wrap:wrap;padding-top:max(10px,env(safe-area-inset-top))}
#net.ok{background:#1b8a4b}
#net button{background:#fff;color:#7a1a14;border:0;border-radius:10px;padding:6px 12px;font-weight:600}
header{display:flex;align-items:center;gap:12px;padding:14px 16px 8px;padding-top:max(14px,env(safe-area-inset-top))}
.logo{width:38px;height:38px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#fff 0,var(--cyan) 28%,var(--vio) 62%,var(--pink) 100%);box-shadow:0 0 18px rgba(124,92,255,.55)}
header .t{flex:1;line-height:1.15}header b{font-size:20px;display:block}header small{color:var(--mute);font-size:12px}
.chip{font-size:12px;padding:5px 10px;border-radius:999px;background:var(--card);color:var(--mute);display:flex;align-items:center;gap:6px}
.chip i{width:8px;height:8px;border-radius:50%;background:var(--mute);display:block}
.chip.ok{color:#bff5d4}.chip.ok i{background:#4ade80;box-shadow:0 0 8px #4ade80}.chip.bad{color:#ffc9c4}.chip.bad i{background:#f87171}
main{padding:0 12px 100px}
section.pane{animation:fade .18s ease}
@keyframes fade{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
nav{position:fixed;left:0;right:0;bottom:0;display:flex;background:rgba(21,25,50,.94);backdrop-filter:blur(10px);padding-bottom:env(safe-area-inset-bottom);border-top:1px solid var(--card);z-index:10}
nav button{flex:1;background:none;border:0;color:var(--mute);padding:9px 0 7px;font:inherit;font-size:11px;position:relative}
nav button svg{width:24px;height:24px;stroke:currentColor;fill:none;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;display:block;margin:0 auto 2px}
nav button.on{color:var(--cyan)}nav button.on::before{content:"";position:absolute;top:0;left:30%;right:30%;height:3px;border-radius:0 0 4px 4px;background:var(--cyan)}
button,input,textarea,select{font:inherit;color:var(--text)}
.btn{background:var(--card);border:0;border-radius:16px;padding:14px 8px;min-height:54px;transition:transform .08s,background .15s}
.btn:active{background:var(--vio);transform:scale(.96)}
.btn.main{background:linear-gradient(135deg,var(--cyan),#6ee7ee);color:#07202a;font-weight:700}
.btn.big{min-height:72px;font-size:26px}
body.offline .btn,body.offline #pad{opacity:.45}
.card{background:var(--panel);border-radius:20px;padding:12px 14px;margin:12px 0}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:10px 0}
input[type=text],input[type=search],textarea,select{width:100%;background:var(--panel);border:1px solid var(--card);border-radius:14px;padding:12px 14px}
input:focus,textarea:focus{outline:2px solid var(--vio);outline-offset:0}
textarea{min-height:80px;resize:vertical}
h3{margin:18px 4px 8px;font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:var(--cyan)}
.pro{font-size:10px;background:var(--vio);color:#fff;border-radius:8px;padding:2px 7px;margin-left:8px;vertical-align:middle;letter-spacing:0}
#log{display:flex;flex-direction:column;gap:8px;padding:8px 0;min-height:46vh}
.msg{max-width:88%;padding:10px 14px 6px;border-radius:18px;white-space:pre-wrap;word-wrap:break-word;animation:fade .15s ease}
.msg time{display:block;font-size:10px;opacity:.55;margin-top:3px;text-align:right}
.me{align-self:flex-end;background:linear-gradient(135deg,var(--vio),#9a7dff);border-bottom-right-radius:6px}
.bot{align-self:flex-start;background:var(--panel);border-bottom-left-radius:6px}
.bot small{display:block;margin-top:6px;color:var(--mute)}
.typing{display:flex;gap:5px;padding:14px}.typing i{width:8px;height:8px;border-radius:50%;background:var(--mute);animation:bl 1s infinite}
.typing i:nth-child(2){animation-delay:.15s}.typing i:nth-child(3){animation-delay:.3s}
@keyframes bl{0%,60%,100%{opacity:.25;transform:none}30%{opacity:1;transform:translateY(-4px)}}
.chips{display:flex;gap:8px;overflow-x:auto;padding:4px 0 10px;scrollbar-width:none}.chips::-webkit-scrollbar{display:none}
.chips button{flex:none;background:var(--panel);border:1px solid var(--card);border-radius:999px;padding:8px 14px;font-size:14px}
.chips button:active{background:var(--vio)}
.row{display:flex;gap:8px;align-items:center}.row>input{flex:1}
.row2{display:block;width:100%;text-align:left;margin:6px 0;padding:12px 14px;min-height:46px}
.lst{display:flex;flex-direction:column}
label.chk{color:var(--mute);font-size:14px;display:flex;gap:8px;align-items:center;margin:6px 4px}
#pad{height:210px;background:var(--panel);border:2px dashed var(--card);border-radius:20px;display:flex;align-items:center;justify-content:center;color:var(--mute);touch-action:none;user-select:none;text-align:center;padding:10px}
#shot{width:100%;border-radius:14px;background:var(--panel);min-height:90px;display:block}
.stat{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.stat div{background:var(--panel);border-radius:16px;padding:12px;color:var(--mute);font-size:13px}.stat b{display:block;font-size:22px;color:var(--text);margin-top:2px}
.sk{height:62px;border-radius:16px;background:linear-gradient(90deg,var(--panel),var(--card),var(--panel));background-size:200% 100%;animation:sk 1.2s infinite}
@keyframes sk{from{background-position:200% 0}to{background-position:-200% 0}}
.err{color:var(--pink);min-height:1.4em}.note{color:var(--mute);font-size:14px;margin:6px 4px}
input[type=range]{width:100%;accent-color:var(--cyan)}
#pair{max-width:420px;margin:0 auto;padding:56px 20px}#pair h1{margin:14px 0 6px}
</style></head><body>
<div id="net" hidden><span id="nettxt"></span><button id="wake" hidden>Включить ПК</button></div>
<div id="pair" hidden>
  <div class="logo" style="width:64px;height:64px"></div>
  <h1>Нова</h1><p style="color:var(--mute)">Введи код, который показывает Нова на компьютере (настройки, «Показать код подключения»).</p>
  <input id="code" type="text" inputmode="numeric" maxlength="6" placeholder="Код из 6 цифр" autocomplete="off">
  <p class="err" id="perr"></p>
  <button class="btn main" id="pbtn" style="width:100%">Подключить</button>
</div>
<div id="app" hidden>
  <header><div class="logo"></div><div class="t"><b id="title">Нова</b><small id="state">пульт</small></div><span class="chip" id="chip"><i></i><span id="chiptxt">…</span></span></header>
  <main>
    <section id="t-chat" class="pane">
      <div id="log"></div>
      <div class="chips" id="quick"><button data-q="проверь компьютер">🖥 Статус ПК</button><button data-q="таймер на 10 минут">⏱ Таймер 10 мин</button><button data-q="который час">🕒 Время</button><button data-q="погода">⛅ Погода</button><button data-q="сделай скриншот">📸 Скриншот</button></div>
      <label class="chk"><input type="checkbox" id="speak"> озвучивать на компьютере</label>
      <div class="row"><input id="msg" type="text" placeholder="Команда или вопрос" autocomplete="off"><button class="btn" id="mic" hidden>🎤</button><button class="btn main" id="send">➤</button></div>
    </section>
    <section id="t-ctl" class="pane" hidden>
      <h3>Музыка</h3>
      <div class="grid">
        <button class="btn big" data-a="prev">⏮</button><button class="btn big main" data-a="playpause">⏯</button><button class="btn big" data-a="next">⏭</button>
        <button class="btn" data-a="voldown">🔉 Тише</button><button class="btn" data-a="mute">🔇 Звук</button><button class="btn" data-a="volup">🔊 Громче</button>
      </div>
      <h3>Компьютер</h3>
      <div class="grid">
        <button class="btn" data-a="lock">🔒<br>Блок</button><button class="btn" data-a="showdesktop">🖥<br>Свернуть всё</button><button class="btn" data-a="taskview">🗂<br>Обзор</button>
        <button class="btn" data-a="desk_prev">◀<br>Стол</button><button class="btn" data-a="sleep" data-confirm="1">💤<br>Сон</button><button class="btn" data-a="desk_next">▶<br>Стол</button>
      </div>
      <h3>Мои сценарии</h3>
      <div class="grid" id="macros"><span style="color:var(--mute);grid-column:1/-1">Сценариев пока нет. Создай голосом: «создай сценарий работа: открой дискорд, открой хром».</span></div>
    </section>
    <section id="t-scr" class="pane" hidden>
      <div class="row" style="margin:8px 0"><button class="btn" id="shotbtn" style="flex:1">Обновить экран</button>
        <select id="quality" style="width:auto"><option value="600">Лёгкое</option><option value="900" selected>Среднее</option><option value="1400">Чёткое</option></select>
        <label class="chk" style="margin:0"><input type="checkbox" id="auto"> авто</label></div>
      <img id="shot" alt="Экран компьютера">
      <p class="note">Нажми на картинку, чтобы кликнуть в этом месте.</p>
      <h3>Тачпад</h3>
      <div id="pad">Двигай пальцем · тап = клик · два пальца = прокрутка</div>
      <div class="grid"><button class="btn" data-m="left">Левая</button><button class="btn" data-m="double">Двойной</button><button class="btn" data-m="right">Правая</button></div>
      <h3>Клавиатура</h3>
      <div class="row"><input id="kbd" type="text" placeholder="Текст для ввода на ПК" autocomplete="off"><button class="btn main" id="kbtn">Ввести</button></div>
      <div class="grid" style="grid-template-columns:repeat(4,1fr)">
        <button class="btn" data-k="enter">⏎</button><button class="btn" data-k="backspace">⌫</button><button class="btn" data-k="esc">Esc</button><button class="btn" data-k="tab">Tab</button>
        <button class="btn" data-k="left">←</button><button class="btn" data-k="up">↑</button><button class="btn" data-k="down">↓</button><button class="btn" data-k="right">→</button>
      </div>
    </section>
    <section id="t-more" class="pane" hidden>
      <h3>Плагины</h3>
      <div class="grid" id="plug"><span style="color:var(--mute);grid-column:1/-1">Загружаю…</span></div>
      <h3>Программы</h3>
      <input id="appq" type="search" placeholder="Найти программу" autocomplete="off">
      <div class="lst" id="apps"></div>
      <h3>Процессы<span class="pro">Pro</span></h3>
      <button class="btn" id="procbtn" style="width:100%">Показать, что занимает память</button>
      <div class="lst" id="procs"></div>
      <h3>Файлы на компьютере<span class="pro">Pro</span></h3>
      <button class="btn" id="filebtn" style="width:100%">Открыть файлы</button>
      <p class="note" id="crumb"></p>
      <div class="lst" id="files"></div>
      <h3>Буфер обмена ПК</h3>
      <button class="btn" id="cget" style="width:100%">Показать буфер ПК</button>
      <textarea id="cview" readonly placeholder="Здесь появится текст из буфера компьютера" style="margin-top:8px"></textarea>
      <button class="btn" id="ccopy" style="width:100%;margin-top:8px">Скопировать на телефон</button>
    </section>
    <section id="t-pc" class="pane" hidden>
      <h3>Состояние компьютера</h3>
      <div class="stat" id="stat"><div class="sk"></div><div class="sk"></div><div class="sk"></div><div class="sk"></div></div>
      <h3>Яркость экрана (ноутбуки)</h3>
      <div class="card"><input type="range" id="bright" min="0" max="100" value="60"></div>
      <h3>В буфер обмена ПК</h3>
      <textarea id="clip" placeholder="Текст или ссылка"></textarea>
      <button class="btn main" id="clipbtn" style="width:100%;margin-top:8px">Отправить в буфер</button>
      <h3>Открыть на ПК</h3>
      <div class="row"><input id="url" type="text" inputmode="url" placeholder="https://..."><button class="btn main" id="urlbtn">Открыть</button></div>
      <h3>Файл с телефона на ПК</h3>
      <input type="file" id="upfile" hidden><button class="btn" id="upbtn" style="width:100%">Выбрать файл (до 15 МБ)</button>
      <div id="appbox" hidden>
        <h3>Приложение</h3>
        <p class="note" id="appver"></p>
        <button class="btn" id="upd" style="width:100%;margin-bottom:8px">Проверить обновление приложения</button>
        <button class="btn" id="chg" style="width:100%;margin-bottom:8px">Мои компьютеры</button>
      </div>
      <h3>Это устройство</h3>
      <button class="btn" id="logout" style="width:100%">Отключить этот телефон</button>
    </section>
  </main>
  <nav>
    <button data-t="chat" class="on"><svg viewBox="0 0 24 24"><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.4A8 8 0 1 1 21 12z"/></svg>Чат</button>
    <button data-t="ctl"><svg viewBox="0 0 24 24"><path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0"/><circle cx="16" cy="6" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="18" r="2"/></svg>Пульт</button>
    <button data-t="scr"><svg viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/></svg>Экран</button>
    <button data-t="more"><svg viewBox="0 0 24 24"><rect x="4" y="4" width="6" height="6" rx="1"/><rect x="14" y="4" width="6" height="6" rx="1"/><rect x="4" y="14" width="6" height="6" rx="1"/><rect x="14" y="14" width="6" height="6" rx="1"/></svg>Ещё</button>
    <button data-t="pc"><svg viewBox="0 0 24 24"><rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/></svg>ПК</button>
  </nav>
</div>
<script>
(function(){
  var $=function(i){return document.getElementById(i)};
  var tok=null;try{tok=localStorage.getItem('nova_token')}catch(e){}
  var APP=window.NovaApp||null,online=true,failN=0,lostAt='',loaded={};

  function buzz(n){try{if(APP&&APP.vibrate)APP.vibrate(n);else if(navigator.vibrate)navigator.vibrate(n)}catch(e){}}
  document.addEventListener('click',function(e){if(e.target.closest&&e.target.closest('.btn,nav button,.chips button'))buzz(10)},true);

  /* ---------- связь с компьютером ---------- */
  function p2(n){return(n<10?'0':'')+n}
  function nowT(){var d=new Date();return p2(d.getHours())+':'+p2(d.getMinutes())}
  function chip(cls,txt){$('chip').className='chip '+cls;$('chiptxt').textContent=txt}
  function setNet(ok){
    var n=$('net');
    if(ok){failN=0;chip('ok','Подключено');
      if(!online){online=true;document.body.classList.remove('offline');n.className='ok';n.hidden=false;$('wake').hidden=true;$('nettxt').textContent='✅ Связь восстановлена';setTimeout(function(){if(online)n.hidden=true},2500)}}
    else{failN++;
      if(failN>=2&&online){online=false;lostAt=nowT();document.body.classList.add('offline');chip('bad','Нет связи');n.className='';n.hidden=false;
        $('nettxt').textContent='⚠ Связь с компьютером потеряна в '+lostAt+'. Пробую подключиться снова…';$('wake').hidden=!(APP&&APP.hasMac&&APP.hasMac())}}
  }
  function ping(){
    if(!tok)return;var c=new AbortController(),to=setTimeout(function(){c.abort()},3500);
    fetch('/api/ping',{headers:{'Authorization':'Bearer '+tok},signal:c.signal}).then(function(r){clearTimeout(to);if(r.status===401){logout();return}setNet(true)}).catch(function(){clearTimeout(to);setNet(false)});
  }
  setInterval(ping,3000);
  window.addEventListener('online',ping);window.addEventListener('offline',function(){failN=2;setNet(false)});
  $('wake').onclick=function(){if(APP&&APP.wake)APP.wake()};
  function api(path,body){
    var o={method:body===undefined?'GET':'POST',headers:{'Authorization':'Bearer '+tok}};
    if(body!==undefined){o.headers['Content-Type']='application/json';o.body=JSON.stringify(body)}
    return fetch(path,o).then(function(r){setNet(true);if(r.status===401){logout();throw new Error('401')}return r}).catch(function(e){if(e.message!=='401')setNet(false);throw e});
  }
  function json(path,body){return api(path,body).then(function(r){return r.json()})}
  function logout(){try{localStorage.removeItem('nova_token')}catch(e){}tok=null;start()}
  function devName(){var m=navigator.userAgent.match(/Android[^;]*;\s*([^)]+)\)/);return m?m[1].trim():(/iPhone/.test(navigator.userAgent)?'iPhone':'Телефон')}
  function toast(t){var d=document.createElement('div');d.textContent=t;d.style.cssText='position:fixed;left:50%;bottom:92px;transform:translateX(-50%);background:var(--card);padding:10px 16px;border-radius:14px;z-index:30;max-width:90%;text-align:center;box-shadow:0 6px 24px rgba(0,0,0,.4)';document.body.appendChild(d);setTimeout(function(){d.remove()},2200)}
  function noNet(){toast('Нет связи с компьютером')}

  /* ---------- подключение ---------- */
  function doPair(){
    $('perr').textContent='';
    fetch('/api/pair',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:$('code').value.trim(),name:devName()})})
      .then(function(r){return r.json().then(function(j){return[r.status,j]})})
      .then(function(a){
        if(a[0]===200){tok=a[1].token;try{localStorage.setItem('nova_token',tok)}catch(e){}history.replaceState(null,'','/');start()}
        else $('perr').textContent=a[1].error||'Не получилось'})
      .catch(function(){$('perr').textContent='Нет связи с компьютером'});
  }
  $('pbtn').onclick=doPair;
  $('code').addEventListener('keydown',function(e){if(e.key==='Enter')doPair()});

  /* ---------- вкладки ---------- */
  var tabs=['chat','ctl','scr','more','pc'],timers=[];
  function tab(t){
    tabs.forEach(function(x){$('t-'+x).hidden=(x!==t)});
    document.querySelectorAll('nav button').forEach(function(b){b.classList.toggle('on',b.dataset.t===t)});
    timers.forEach(clearInterval);timers=[];window.scrollTo(0,0);
    if(t==='ctl')loadMacros();
    if(t==='more'){loadPlug();if(!loaded.apps){loaded.apps=1;loadApps()}}
    if(t==='pc'){loadStat();timers.push(setInterval(loadStat,4000))}
    if(t==='scr'){shot();timers.push(setInterval(function(){if($('auto').checked&&online)shot()},2000))}
  }
  document.querySelectorAll('nav button').forEach(function(b){b.onclick=function(){tab(b.dataset.t)}});

  /* ---------- чат ---------- */
  function bubble(cls,text,small){
    var d=document.createElement('div');d.className='msg '+cls;d.appendChild(document.createTextNode(text));
    if(small){var s=document.createElement('small');s.textContent=small;d.appendChild(s)}
    var t=document.createElement('time');t.textContent=nowT();d.appendChild(t);
    $('log').appendChild(d);window.scrollTo(0,document.body.scrollHeight);return d;
  }
  function typing(){var d=document.createElement('div');d.className='msg bot typing';d.innerHTML='<i></i><i></i><i></i>';$('log').appendChild(d);window.scrollTo(0,document.body.scrollHeight);return d}
  function send(text){
    text=(text||$('msg').value).trim();if(!text)return;
    if(!online){noNet();return}
    $('msg').value='';bubble('me',text);var w=typing();
    json('/api/cmd',{text:text,speak:$('speak').checked}).then(function(j){
      w.remove();if(j.reply||j.details)bubble('bot',j.reply||'Готово',(j.details||'').replace(/\*\*/g,'').replace(/`/g,''));else bubble('bot','Готово')})
      .catch(function(){w.remove();bubble('bot','Нет связи с компьютером. Я пробую подключиться снова.')});
  }
  $('send').onclick=function(){send()};
  $('msg').addEventListener('keydown',function(e){if(e.key==='Enter')send()});
  document.querySelectorAll('#quick button').forEach(function(b){b.onclick=function(){send(b.dataset.q)}});
  var SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(APP||(SR&&window.isSecureContext))$('mic').hidden=false;
  $('mic').onclick=function(){
    if(APP){APP.listen();return}
    var r=new SR();r.lang=navigator.language||'ru-RU';r.onresult=function(e){send(e.results[0][0].transcript)};r.start()};
  window.novaVoice=function(t){send(t)};

  /* ---------- кнопки ---------- */
  document.querySelectorAll('[data-a]').forEach(function(b){b.onclick=function(){
    if(!online){noNet();return}
    if(b.dataset.confirm&&!confirm('Перевести компьютер в спящий режим?'))return;
    json('/api/action',{a:b.dataset.a}).then(function(j){if(j.reply)toast(j.reply)})}});
  function loadMacros(){json('/api/macros').then(function(j){
    var box=$('macros');if(!j.macros.length)return;box.textContent='';
    j.macros.forEach(function(n){var b=document.createElement('button');b.className='btn';b.textContent='▶ '+n;
      b.onclick=function(){json('/api/cmd',{text:n,speak:false}).then(function(r){toast(r.reply||'Готово')})};box.appendChild(b)})}).catch(function(){})}

  /* ---------- экран, тачпад, клавиатура ---------- */
  var lastUrl=null,loading=false;
  function shot(){
    if(loading||!online)return;loading=true;
    api('/api/screen?w='+$('quality').value).then(function(r){return r.blob()}).then(function(b){
      if(lastUrl)URL.revokeObjectURL(lastUrl);lastUrl=URL.createObjectURL(b);$('shot').src=lastUrl;loading=false}).catch(function(){loading=false});
  }
  $('shotbtn').onclick=shot;$('quality').onchange=shot;
  $('shot').onclick=function(e){var r=this.getBoundingClientRect();json('/api/mouse',{fx:(e.clientX-r.left)/r.width,fy:(e.clientY-r.top)/r.height,click:'left'}).then(function(){setTimeout(shot,500)})};
  var pad=$('pad'),tp={x:0,y:0,n:0,moved:0,t:0,dx:0,dy:0,sc:0,busy:false};
  function avg(e,k){var s=0;for(var i=0;i<e.touches.length;i++)s+=e.touches[i][k];return s/e.touches.length}
  pad.addEventListener('touchstart',function(e){e.preventDefault();tp.n=e.touches.length;tp.x=avg(e,'clientX');tp.y=avg(e,'clientY');tp.moved=0;tp.t=Date.now()},{passive:false});
  pad.addEventListener('touchmove',function(e){e.preventDefault();tp.n=Math.max(tp.n,e.touches.length);
    var x=avg(e,'clientX'),y=avg(e,'clientY'),dx=x-tp.x,dy=y-tp.y;tp.x=x;tp.y=y;tp.moved+=Math.abs(dx)+Math.abs(dy);
    if(e.touches.length>=2)tp.sc+=dy;else{tp.dx+=dx*2.2;tp.dy+=dy*2.2}},{passive:false});
  pad.addEventListener('touchend',function(e){e.preventDefault();if(tp.moved<10&&Date.now()-tp.t<350){buzz(8);json('/api/mouse',{click:tp.n>=2?'right':'left'}).catch(function(){})}},{passive:false});
  setInterval(function(){
    if(!online||tp.busy||(!tp.dx&&!tp.dy&&!tp.sc))return;
    var b={dx:Math.round(tp.dx),dy:Math.round(tp.dy),scroll:Math.round(tp.sc/6)};tp.dx=tp.dy=tp.sc=0;
    if(!b.dx&&!b.dy&&!b.scroll)return;tp.busy=true;json('/api/mouse',b).then(function(){tp.busy=false}).catch(function(){tp.busy=false});
  },40);
  document.querySelectorAll('[data-m]').forEach(function(b){b.onclick=function(){json('/api/mouse',{click:b.dataset.m}).catch(noNet)}});
  document.querySelectorAll('[data-k]').forEach(function(b){b.onclick=function(){json('/api/key',{key:b.dataset.k}).catch(noNet)}});
  $('kbtn').onclick=function(){var t=$('kbd').value;if(!t)return;json('/api/key',{text:t}).then(function(){$('kbd').value=''}).catch(noNet)};

  /* ---------- вкладка «Ещё»: плагины, программы, процессы, файлы, буфер ---------- */
  function loadPlug(){json('/api/plugins').then(function(j){
    var box=$('plug');box.textContent='';
    if(!j.buttons.length){var p=document.createElement('span');p.style.cssText='color:var(--mute);grid-column:1/-1';p.textContent='Плагины не установлены или не добавили кнопок.';box.appendChild(p);return}
    j.buttons.forEach(function(b){var el=document.createElement('button');el.className='btn';el.textContent=b.label;
      el.onclick=function(){json('/api/cmd',{text:b.text,speak:false}).then(function(r){toast(r.reply||'Готово')}).catch(noNet)};box.appendChild(el)})}).catch(function(){})}
  var allApps=[];
  function loadApps(){json('/api/apps').then(function(j){allApps=j.apps||[];renderApps()}).catch(function(){loaded.apps=0})}
  function renderApps(){
    var q=$('appq').value.trim().toLowerCase(),box=$('apps');box.textContent='';
    allApps.filter(function(a){return!q||a.indexOf(q)>=0}).slice(0,40).forEach(function(a){
      var b=document.createElement('button');b.className='btn row2';b.textContent='▶ '+a;
      b.onclick=function(){json('/api/cmd',{text:'открой '+a,speak:false}).then(function(r){toast(r.reply||'Запускаю')}).catch(noNet)};box.appendChild(b)});
  }
  $('appq').addEventListener('input',renderApps);
  function addBtn(box,t,fn){var b=document.createElement('button');b.className='btn row2';b.textContent=t;b.onclick=fn;box.appendChild(b)}
  $('procbtn').onclick=function(){
    json('/api/procs').then(function(j){
      var box=$('procs');box.textContent='';
      if(j.pro_required){var p=document.createElement('p');p.className='note';p.textContent=j.reply;box.appendChild(p);return}
      j.procs.forEach(function(p){addBtn(box,'✖ '+p.name+' · '+p.mb+' МБ'+(p.count>1?' ×'+p.count:''),function(){
        if(!confirm('Закрыть '+p.name+'?'))return;
        json('/api/kill',{name:p.name}).then(function(r){toast(r.reply||'Готово');$('procbtn').click()})})})}).catch(noNet);
  };
  function fmtSize(n){return n>1048576?(n/1048576).toFixed(1)+' МБ':n>1024?Math.round(n/1024)+' КБ':n+' Б'}
  var fs={root:'',path:''};
  function loadFiles(){
    var q=fs.root===''?'/api/files':'/api/files?root='+fs.root+'&p='+encodeURIComponent(fs.path),box=$('files');
    json(q).then(function(j){
      box.textContent='';
      if(j.pro_required||j.error){$('crumb').textContent=j.reply||j.error;return}
      if(j.roots){$('crumb').textContent='Выбери папку';j.roots.forEach(function(n,i){addBtn(box,'📁 '+n,function(){fs.root=String(i);fs.path='';loadFiles()})});return}
      $('crumb').textContent='/'+fs.path;
      if(fs.path)addBtn(box,'⬆ Вверх',function(){fs.path=fs.path.split('/').slice(0,-1).join('/');loadFiles()});
      addBtn(box,'🏠 К списку папок',function(){fs.root='';fs.path='';loadFiles()});
      j.items.forEach(function(it){addBtn(box,(it.dir?'📁 ':'📄 ')+it.name+(it.dir?'':'  ·  '+fmtSize(it.size)),function(){
        var p=fs.path?fs.path+'/'+it.name:it.name;
        if(it.dir){fs.path=p;loadFiles()}else{location.href='/api/download?root='+fs.root+'&p='+encodeURIComponent(p)+'&t='+encodeURIComponent(tok)}})});
    }).catch(noNet);
  }
  $('filebtn').onclick=function(){fs.root='';fs.path='';loadFiles()};
  $('cget').onclick=function(){json('/api/clip_get').then(function(j){$('cview').value=j.text||'(пусто)'}).catch(noNet)};
  $('ccopy').onclick=function(){var t=$('cview').value;if(!t)return;
    if(navigator.clipboard&&window.isSecureContext)navigator.clipboard.writeText(t).then(function(){toast('Скопировано')});
    else{$('cview').select();try{document.execCommand('copy');toast('Скопировано')}catch(e){toast('Выдели и скопируй вручную')}}};

  /* ---------- вкладка «ПК» ---------- */
  function loadStat(){json('/api/status').then(function(s){
    $('title').textContent=s.name;$('state').textContent=s.state_text||'пульт';
    var h=[['Процессор',s.cpu+'%'],['Память',s.ram+'%'],['Диск свободно',s.disk_free+' ГБ'],['Батарея',s.battery==null?'нет':(s.battery+'%'+(s.charging?' ⚡':''))],['Версия Новы',s.version],['Pro',s.pro?'активен':'нет']];
    var box=$('stat');box.textContent='';h.forEach(function(r){var d=document.createElement('div');d.textContent=r[0];var b=document.createElement('b');b.textContent=r[1];d.appendChild(b);box.appendChild(d)});
    if(APP&&APP.setMac&&s.mac)APP.setMac(s.mac);
  }).catch(function(){})}
  var bt=null;$('bright').oninput=function(){var v=this.value;clearTimeout(bt);bt=setTimeout(function(){json('/api/cmd',{text:'яркость '+v,speak:false}).then(function(r){toast(r.reply||'Готово')}).catch(noNet)},400)};
  $('clipbtn').onclick=function(){var t=$('clip').value;if(!t)return;json('/api/clip',{text:t}).then(function(){toast('Отправлено');$('clip').value=''}).catch(noNet)};
  $('urlbtn').onclick=function(){var u=$('url').value.trim();if(!u)return;if(!/^https?:\/\//i.test(u))u='https://'+u;json('/api/open',{url:u}).then(function(j){toast(j.reply||'Открываю');$('url').value=''}).catch(noNet)};
  $('upbtn').onclick=function(){$('upfile').click()};
  $('upfile').onchange=function(){var f=this.files[0];if(!f)return;if(f.size>15*1024*1024){toast('Файл больше 15 МБ');return}
    var rd=new FileReader();rd.onload=function(){json('/api/upload',{name:f.name,data:rd.result.split(',')[1]}).then(function(j){toast(j.reply||'Готово')}).catch(noNet)};rd.readAsDataURL(f);this.value=''};
  $('logout').onclick=function(){if(confirm('Отключить этот телефон от Новы?'))logout()};
  if(APP){$('appbox').hidden=false;try{$('appver').textContent='Версия приложения: '+APP.appVersion()}catch(e){}
    $('upd').onclick=function(){APP.checkUpdate()};$('chg').onclick=function(){APP.changeServer()}}

  /* ---------- старт ---------- */
  function start(){
    if(!tok){$('app').hidden=true;$('pair').hidden=false;var m=location.search.match(/pair=(\d{6})/);if(m){$('code').value=m[1];doPair()}return}
    $('pair').hidden=true;$('app').hidden=false;loadStat();ping();
    if(!$('log').firstChild)bubble('bot','Привет! Напиши команду или вопрос, или нажми на подсказку ниже.')
  }
  start();
})();
</script></body></html>
"""


def make_remote_server(app, port):
    """Маленький сервер для пульта. Пускает только устройства из локальной сети, а команды только с личным ключом."""
    class H(BaseHTTPRequestHandler):
        timeout = 30

        def log_message(self, *a): pass

        def _send(self, code, body, ctype="application/json; charset=utf-8"):
            if isinstance(body, (dict, list)): body = json.dumps(body, ensure_ascii=False).encode("utf-8")
            elif isinstance(body, str): body = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store"); self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers(); self.wfile.write(body)

        def _file(self, t):
            if t is None or not t.is_file(): return self._send(404, {"error": "файл недоступен"})
            size = t.stat().st_size
            if size > 200 * 1024 * 1024: return self._send(413, {"error": "файл больше 200 МБ"})
            ascii_name = t.name.encode("ascii", "replace").decode().replace('"', "_").replace("?", "_")
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream"); self.send_header("Content-Length", str(size))
            self.send_header("Content-Disposition", "attachment; filename=\"" + ascii_name + "\"; filename*=UTF-8''" + quote(t.name))
            self.end_headers()
            with open(t, "rb") as f: shutil.copyfileobj(f, self.wfile)

        def _local(self):
            try:
                ip = ipaddress.ip_address(self.client_address[0].split("%")[0])
                return ip.is_private or ip.is_loopback or ip.is_link_local
            except Exception:
                return False

        def _auth(self):
            h = self.headers.get("Authorization", "")
            if h.startswith("Bearer "): return app.remote_device(h[7:].strip())
            if self.path.startswith("/api/download"):          # скачивание файла браузером: ключ в адресе
                t = (parse_qs(urlparse(self.path).query).get("t") or [""])[0]
                return app.remote_device(t) if t else None
            return None

        def _body(self):
            n = int(self.headers.get("Content-Length") or 0)
            lim = 25_000_000 if self.path.startswith("/api/upload") else 65536
            if n > lim: raise ValueError("слишком большой запрос")
            return json.loads(self.rfile.read(n).decode("utf-8") or "{}") if n else {}

        def do_GET(self):
            if not self._local(): return self._send(403, {"error": "только локальная сеть"})
            path = self.path.split("?")[0]
            if path == "/": return self._send(200, REMOTE_HTML, "text/html; charset=utf-8")
            if path == "/manifest.json":
                return self._send(200, {"name": "Нова: пульт", "short_name": "Нова", "start_url": "/", "display": "standalone",
                                        "background_color": "#0b0d1a", "theme_color": "#0b0d1a"}, "application/manifest+json")
            if not self._auth(): return self._send(401, {"error": "нужно подключение"})
            try:
                if path == "/api/status": return self._send(200, app.remote_status())
                if path == "/api/macros": return self._send(200, {"macros": list(app.mem.d.get("macros", {}))})
                q = parse_qs(urlparse(self.path).query)
                if path == "/api/screen": return self._send(200, app.remote_screen(max(400, min(1600, int((q.get("w") or ["900"])[0])))), "image/jpeg")
                if path == "/api/ping": return self._send(200, {"ok": 1})
                if path == "/api/plugins": return self._send(200, {"buttons": app.plugin_buttons()})
                if path == "/api/apps": return self._send(200, {"apps": app.remote_apps()})
                if path == "/api/clip_get": return self._send(200, {"text": app.remote_clip_get()})
                if path in ("/api/procs", "/api/files", "/api/download") and not app.is_pro():
                    return self._send(402, {"pro_required": True, "reply": PRO_TEXT})
                if path == "/api/procs": return self._send(200, {"procs": app.remote_procs()})
                if path == "/api/files":
                    root = (q.get("root") or [""])[0]
                    if root == "": return self._send(200, {"roots": [n for n, _ in app.fs_roots()]})
                    data = app.fs_list(root, (q.get("p") or [""])[0])
                    return self._send(200, data) if data is not None else self._send(404, {"error": "папка недоступна"})
                if path == "/api/download": return self._file(app.fs_resolve((q.get("root") or ["0"])[0], (q.get("p") or [""])[0]))
            except Exception as ex:
                log_err("remote-get", ex); return self._send(500, {"error": str(ex)[:200]})
            self._send(404, {"error": "нет такой страницы"})

        def do_POST(self):
            if not self._local(): return self._send(403, {"error": "только локальная сеть"})
            path = self.path.split("?")[0]
            try:
                body = self._body()
                if path == "/api/pair":
                    code, obj = app.remote_pair(self.client_address[0], body.get("code", ""), str(body.get("name", "")))
                    return self._send(code, obj)
                if not self._auth(): return self._send(401, {"error": "нужно подключение"})
                if path == "/api/cmd": return self._send(200, app.remote_cmd(str(body.get("text", "")), bool(body.get("speak"))))
                if path == "/api/action": return self._send(200, {"reply": app.remote_action(str(body.get("a", "")))})
                if path == "/api/mouse": return self._send(200, {"reply": app.remote_mouse(body)})
                if path == "/api/key": return self._send(200, {"reply": app.remote_key(body)})
                if path == "/api/clip": return self._send(200, {"reply": app.remote_clip(str(body.get("text", "")))})
                if path == "/api/open": return self._send(200, {"reply": app.remote_open(str(body.get("url", "")))})
                if path == "/api/upload": return self._send(200, {"reply": app.remote_upload(str(body.get("name", "")), str(body.get("data", "")))})
                if path == "/api/kill":
                    if not app.is_pro(): return self._send(402, {"pro_required": True, "reply": PRO_TEXT})
                    return self._send(200, {"reply": app.remote_kill(str(body.get("name", "")))})
            except Exception as ex:
                log_err("remote-post", ex); return self._send(500, {"error": str(ex)[:200]})
            self._send(404, {"error": "нет такой страницы"})

    class Srv(ThreadingHTTPServer):
        daemon_threads = True
        allow_reuse_address = True
    return Srv(("0.0.0.0", int(port)), H)


TG_API = "https://api.telegram.org"
TG_MENU = [[("⏮", "a:prev"), ("⏯", "a:playpause"), ("⏭", "a:next")], [("🔉", "a:voldown"), ("🔇", "a:mute"), ("🔊", "a:volup")],
           [("🔒 Блок", "a:lock"), ("🖥 Свернуть всё", "a:showdesktop")], [("◀ Стол", "a:desk_prev"), ("▶ Стол", "a:desk_next")],
           [("📸 Экран", "s:screen"), ("📊 Статус", "s:status")], [("📋 Буфер", "s:clip"), ("▶ Сценарии", "s:macros")],
           [("📂 Файлы", "s:files"), ("⚙ Процессы", "s:proc")], [("💤 Сон", "s:sleep")]]


def tg_kb(menu=None):
    return [[{"text": t, "callback_data": d} for t, d in row] for row in (menu or TG_MENU)]


def tg_clean(ex):
    """Убирает токен бота из текста ошибки, чтобы он не попал в лог."""
    return re.sub(r"bot\d+:[A-Za-z0-9_-]+", "bot***", str(ex))


from urllib.parse import parse_qs, urlparse

LICENSE_PUBKEY = "838cf3144a35e71fd3dac512ebaa785fbec8900466ca5815fe8abd418701b792"          # публичный ключ автора (hex). Вписывается командой: python license_tool.py setpub nova.py
BOOSTY_URL = "https://boosty.to/fundreamer365"          # ЗАМЕНИ на ссылку на свою страницу Boosty
PRO_TEXT = "Это функция Pro. Оформи подписку на Boosty и вставь ключ в настройках Новы: " + BOOSTY_URL

_ED_P = 2 ** 255 - 19
_ED_Q = 2 ** 252 + 27742317777372353535851937790883648493
_ED_D = -121665 * pow(121666, _ED_P - 2, _ED_P) % _ED_P
_ED_I = pow(2, (_ED_P - 1) // 4, _ED_P)


def _ed_inv(x): return pow(x, _ED_P - 2, _ED_P)


def _ed_add(P, Q):
    A, B = (P[1] - P[0]) * (Q[1] - Q[0]) % _ED_P, (P[1] + P[0]) * (Q[1] + Q[0]) % _ED_P
    C, D = 2 * P[3] * Q[3] * _ED_D % _ED_P, 2 * P[2] * Q[2] % _ED_P
    E, F, G, H = B - A, D - C, D + C, B + A
    return (E * F % _ED_P, G * H % _ED_P, F * G % _ED_P, E * H % _ED_P)


def _ed_mul(s, P):
    Q = (0, 1, 1, 0)
    while s > 0:
        if s & 1: Q = _ed_add(Q, P)
        P = _ed_add(P, P); s >>= 1
    return Q


def _ed_x(y, sign):
    if y >= _ED_P: return None
    x2 = (y * y - 1) * _ed_inv(_ED_D * y * y + 1)
    if x2 == 0: return None if sign else 0
    x = pow(x2, (_ED_P + 3) // 8, _ED_P)
    if (x * x - x2) % _ED_P != 0: x = x * _ED_I % _ED_P
    if (x * x - x2) % _ED_P != 0: return None
    if (x & 1) != sign: x = _ED_P - x
    return x


def _ed_pt(s):
    if len(s) != 32: return None
    y = int.from_bytes(s, "little"); sign = y >> 255; y &= (1 << 255) - 1
    x = _ed_x(y, sign)
    return None if x is None else (x, y, 1, x * y % _ED_P)


_ED_GY = 4 * _ed_inv(5) % _ED_P
_ED_G = (_ed_x(_ED_GY, 0), _ED_GY, 1, _ed_x(_ED_GY, 0) * _ED_GY % _ED_P)


def ed25519_verify(public, msg, sig):
    """Проверка подписи Ed25519 (RFC 8032). Нужна, чтобы убедиться, что ключ Pro выпустил автор."""
    if len(public) != 32 or len(sig) != 64: return False
    A, R = _ed_pt(public), _ed_pt(sig[:32])
    s = int.from_bytes(sig[32:], "little")
    if A is None or R is None or s >= _ED_Q: return False
    h = int.from_bytes(hashlib.sha512(sig[:32] + public + msg).digest(), "little") % _ED_Q
    L, Rr = _ed_mul(s, _ED_G), _ed_add(R, _ed_mul(h, A))
    return (L[0] * Rr[2] - Rr[0] * L[2]) % _ED_P == 0 and (L[1] * Rr[2] - Rr[1] * L[2]) % _ED_P == 0


_LIC_CACHE = {}


def license_check(key):
    """(активен ли Pro, пояснение). Ключ подписан автором и содержит дату окончания."""
    key = (key or "").strip()
    if not key: return False, "Ключ не введён. Без Pro всё остальное в Нове работает."
    day = time.strftime("%Y-%m-%d", time.gmtime())
    hit = _LIC_CACHE.get(key)
    if hit and hit[0] == day: return hit[1]
    res = (False, "Ключ не читается.")
    try:
        parts = key.split(".")
        if not LICENSE_PUBKEY: res = (False, "Pro пока не настроен автором.")
        elif len(parts) != 3 or parts[0] != "NOVA1": res = (False, "Неверный формат ключа.")
        else:
            dec = lambda s: base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
            payload, sig = dec(parts[1]), dec(parts[2])
            if not ed25519_verify(bytes.fromhex(LICENSE_PUBKEY), payload, sig): res = (False, "Ключ не прошёл проверку подписи.")
            else:
                d = json.loads(payload.decode("utf-8"))
                if d.get("tier") != "pro": res = (False, "Это ключ другого уровня.")
                elif day > str(d.get("exp", "")): res = (False, f"Срок ключа истёк {d.get('exp')}. Новый ключ в посте для подписчиков.")
                else: res = (True, f"Pro активен до {d.get('exp')} · {d.get('name', '')}")
    except Exception as ex:
        log_err("license", ex)
    _LIC_CACHE[key] = (day, res)
    return res


def my_mac():
    """MAC-адрес этого компьютера (нужен приложению для включения ПК по сети, Wake-on-LAN)."""
    try:
        import uuid
        n = uuid.getnode()
        return ":".join(f"{(n >> s) & 0xff:02x}" for s in range(40, -1, -8))
    except Exception:
        return ""


PLUGIN_DOCS_URL = "https://github.com/fundreamer365/Nova/blob/main/PLUGINS.md"
PLUGINS_DIR = HOME / "plugins"
_PL_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{2,40}$")
_PL_VER = re.compile(r"^\d+(\.\d+){0,2}$")
_PL_MAX = 2 * 1024 * 1024
_PL_DEPTH = threading.local()


def plugin_fp(pub_hex):
    """Отпечаток открытого ключа: короткая запись, по которой можно узнать автора плагина."""
    h = hashlib.sha256(bytes.fromhex(pub_hex)).hexdigest()[:16]
    return "-".join(h[i:i + 4] for i in range(0, 16, 4))


def plugin_trust(manifest_b, code_b, sig):
    """Уровень доверия: official (подпись автора Новы), signed (чужая верная подпись), unsigned, broken (подделка)."""
    if not sig: return "unsigned", ""
    try:
        pub = bytes.fromhex(str(sig["pubkey"]))
        dec = lambda s: base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
        digest = hashlib.sha256(manifest_b + b"\0" + code_b).digest()
        if not ed25519_verify(pub, digest, dec(str(sig["sig"]))): return "broken", ""
        return ("official" if LICENSE_PUBKEY and pub.hex() == LICENSE_PUBKEY.lower() else "signed"), plugin_fp(pub.hex())
    except Exception:
        return "broken", ""


def plugin_check_manifest(mf):
    if not isinstance(mf, dict): raise ValueError("manifest.json должен быть объектом")
    for k in ("id", "name", "version", "author", "description"):
        if not isinstance(mf.get(k), str) or not mf[k].strip(): raise ValueError(f"в manifest.json нет поля «{k}»")
    if not _PL_ID.match(mf["id"]): raise ValueError("неверный id плагина")
    if not _PL_VER.match(mf["version"]): raise ValueError("неверная версия плагина")
    if mf.get("requires", "") not in ("", "pro"): raise ValueError("неверное поле requires")
    if len(mf["name"]) > 40 or len(mf["author"]) > 60 or len(mf["description"]) > 300:
        raise ValueError("слишком длинное название, автор или описание")


def plugin_inspect(data):
    """Читает .novaplugin и проверяет его. Ничего не выполняет."""
    if len(data) > _PL_MAX: raise ValueError("файл больше 2 МБ")
    try: z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile: raise ValueError("это не файл плагина")
    names = set(z.namelist())
    if not {"manifest.json", "plugin.py"} <= names or names - {"manifest.json", "plugin.py", "signature.json", "README.md"}:
        raise ValueError("внутри должны быть только manifest.json, plugin.py и (по желанию) signature.json, README.md")

    def rd(n):
        with z.open(n) as f: b = f.read(_PL_MAX + 1)
        if len(b) > _PL_MAX: raise ValueError("файл внутри плагина слишком большой")
        return b
    manifest_b, code_b = rd("manifest.json"), rd("plugin.py")
    try: mf = json.loads(manifest_b.decode("utf-8"))
    except Exception: raise ValueError("manifest.json не читается")
    plugin_check_manifest(mf)
    try: compile(code_b, "plugin.py", "exec")
    except SyntaxError as ex: raise ValueError(f"в plugin.py ошибка: {ex.msg} (строка {ex.lineno})")
    sig = None
    if "signature.json" in names:
        try: sig = json.loads(rd("signature.json").decode("utf-8"))
        except Exception: sig = {"pubkey": "", "sig": ""}      # нечитаемая подпись считается подделкой
    trust, fp = plugin_trust(manifest_b, code_b, sig)
    return {"mf": mf, "manifest_b": manifest_b, "code_b": code_b, "sig": sig, "trust": trust, "fp": fp}


class _PlugTask:
    def __init__(self, stop): self._stop = stop
    def cancel(self): self._stop.set()


class PluginAPI:
    """Всё, что Нова даёт плагину. Остальное плагин делает обычным Python (см. PLUGINS.md)."""
    def __init__(self, app, pid, trust):
        self._app, self.id, self.trust, self.version = app, pid, trust, VERSION
        self._cmds, self._buttons, self._stops = [], [], []

    @property
    def cfg(self): return self._app.mem.d.setdefault("plugins_cfg", {}).setdefault(self.id, {})

    def save(self): self._app.mem.save()

    def command(self, pattern, handler): self._cmds.append((re.compile(pattern, re.I), handler))

    def button(self, label, text): self._buttons.append({"label": str(label)[:30], "text": str(text)[:200]})

    def log(self, text): log_err("plugin:" + self.id, RuntimeError(str(text)))

    def notify(self, text): self._app.ui(self._app.put, f"🔌 {text}\n\n", "time")

    def say(self, text): threading.Thread(target=self._app.notify, args=(str(text),), daemon=True).start()

    def tg(self, text): self._app.tg_notify(str(text))

    def ai(self, prompt, system=""):
        msgs = ([{"role": "system", "content": str(system)[:2000]}] if system else []) + [{"role": "user", "content": str(prompt)[:6000]}]
        try: return self._app.post_ai(msgs).json()["choices"][0]["message"]["content"].strip()
        except Exception as ex:
            log_err("plugin-ai:" + self.id, ex); return ""

    def run(self, text):
        d = getattr(_PL_DEPTH, "n", 0)
        if d >= 2: return ""
        _PL_DEPTH.n = d + 1
        try: res = self._app.route(str(text))
        finally: _PL_DEPTH.n = d
        if isinstance(res, tuple): return str(res[0]) + (("\n" + str(res[1])) if res[1] else "")
        return str(res or "")

    def macros(self): return list(self._app.mem.d.get("macros", {}))

    def is_pro(self): return self._app.is_pro()

    def clipboard_get(self): return self._app.on_main(self._app.clip) or ""

    def clipboard_set(self, text): self._app.on_main(lambda: self._app.copy_text(str(text)[:20000]))

    def _safe(self, fn):
        try: fn()
        except Exception as ex: log_err("plugin:" + self.id, ex)

    def after(self, seconds, fn):
        stop = threading.Event(); self._stops.append(stop)

        def go():
            if not stop.wait(float(seconds)): self._safe(fn)
        threading.Thread(target=go, daemon=True).start()
        return _PlugTask(stop)

    def every(self, seconds, fn):
        stop = threading.Event(); self._stops.append(stop)

        def go():
            while not stop.wait(max(0.5, float(seconds))): self._safe(fn)
        threading.Thread(target=go, daemon=True).start()
        return _PlugTask(stop)

    def open_url(self, url):
        if re.match(r"https?://\S+$", str(url)): webbrowser.open(str(url))

    def _stop_all(self):
        for s in self._stops: s.set()


class PluginDrop(QLabel):
    """Область, на которую перетаскивают файл плагина (.novaplugin)."""
    def __init__(self, on_files, on_click):
        super().__init__(tr("⬇ Перетащи сюда файл плагина (.novaplugin)\nили нажми, чтобы выбрать"))
        self.on_files, self.on_click = on_files, on_click
        self.setAcceptDrops(True); self.setAlignment(Qt.AlignmentFlag.AlignCenter); self.setMinimumHeight(86)
        self.setCursor(Qt.CursorShape.PointingHandCursor); self._style(False)

    def _style(self, hot):
        self.setStyleSheet(f"border:2px dashed {CYAN if hot else VIO};border-radius:16px;color:{TEXT if hot else MUTE};background:{PANEL};padding:12px;")

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls(): e.acceptProposedAction(); self._style(True)

    def dragLeaveEvent(self, e): self._style(False)

    def dropEvent(self, e):
        self._style(False)
        fs = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if fs: self.on_files(fs)

    def mousePressEvent(self, e): self.on_click()


# ---------- память и настройки ----------
class Memory:
    FILE = HOME / "memory.json"

    def __init__(self):
        self.lock = threading.RLock()
        self.d = {"facts": [], "requests": [], "history": [], "cfg": {}}
        fresh = not self.FILE.exists()
        try: self.d.update(json.loads(self.FILE.read_text("utf-8")))
        except Exception: pass
        old = {k: self.d[k] for k in ("voice", "rate") if k in self.d}          # миграция со старой версии
        self.cfg = {**DEFAULT_CFG, **old, **self.d.get("cfg", {})}
        if self.cfg.get("ver", 0) < 6:        # миграция: отклик на имя включён по умолчанию, рабочая папка — настоящий рабочий стол
            self.cfg.update(wake=True, work_dir=DEFAULT_CFG["work_dir"])
        self.cfg["ver"] = DEFAULT_CFG["ver"]
        if "ui_lang" not in self.cfg:        # язык интерфейса: на свежей установке по языку Windows, у старых пользователей остаётся русский
            self.cfg["ui_lang"] = "en" if (fresh and sys_lang() != "ru") else "ru"
            if self.cfg["ui_lang"] == "en": self.cfg.update(voice="Ava · multilingual", lang="en-US", name="Nova")
        _k = str(self.cfg.get("ai_key", "")); self.cfg["ai_key"] = dpapi_unprotect(_k)
        _t = str(self.cfg.get("tg_token", "")); self.cfg["tg_token"] = dpapi_unprotect(_t)
        self.d["cfg"] = self.cfg
        if (_k and not _k.startswith("dpapi:")) or (_t and not _t.startswith("dpapi:")): self.save()      # старый ключ в открытом виде: сразу шифруем

    def _for_disk(self):
        """Копия данных для записи на диск: ключ ИИ шифруется средствами Windows."""
        data = dict(self.d); cfg = dict(self.cfg)
        if cfg.get("ai_key"): cfg["ai_key"] = dpapi_protect(str(cfg["ai_key"]))
        if cfg.get("tg_token"): cfg["tg_token"] = dpapi_protect(str(cfg["tg_token"]))
        data["cfg"] = cfg
        return data

    def save(self):
        with self.lock:
            try:
                self.FILE.parent.mkdir(parents=True, exist_ok=True)
                tmp = self.FILE.with_suffix(".tmp")
                tmp.write_text(json.dumps(self._for_disk(), ensure_ascii=False, indent=1), "utf-8"); os.replace(tmp, self.FILE)
            except Exception: pass

    def fact(self, f):
        f = f.strip()
        with self.lock:
            if f and f.lower() not in [x.lower() for x in self.d["facts"]]:
                self.d["facts"] = (self.d["facts"] + [f])[-60:]; self.save()

    def request(self, t):
        with self.lock: self.d["requests"] = (self.d["requests"] + [t])[-100:]; self.save()


# ---------- озвучка: один event loop, параллельный синтез, кэш на диске ----------
class Speaker:
    def __init__(self, app):
        self.app, self.mem = app, app.mem
        self.skip, self.q, self.err = threading.Event(), queue.Queue(), False
        self.loop = asyncio.new_event_loop()
        threading.Thread(target=self.loop.run_forever, daemon=True).start()
        self.sem = asyncio.run_coroutine_threadsafe(self._mk_sem(), self.loop).result()
        CACHE.mkdir(parents=True, exist_ok=True); self.prune()
        try: pygame.mixer.init(); self.ok = True
        except Exception: self.ok = False
        threading.Thread(target=self.worker, daemon=True).start()

    @staticmethod
    async def _mk_sem(): return asyncio.Semaphore(3)

    @staticmethod
    def prune(keep=300):
        try:
            fs = sorted(CACHE.glob("*.mp3"), key=lambda p: p.stat().st_mtime, reverse=True)
            for p in fs[keep:]:
                p.unlink(missing_ok=True); p.with_suffix(".json").unlink(missing_ok=True)
        except Exception: pass

    @staticmethod
    def clear_cache():
        for p in CACHE.glob("*"):
            try: p.unlink()
            except Exception: pass

    async def synth(self, text, voice, rate, pitch):
        key = hashlib.sha1(f"{voice}|{rate}|{pitch}|{text}".encode()).hexdigest()[:24]
        mp3, js = CACHE / (key + ".mp3"), CACHE / (key + ".json")
        if mp3.exists() and js.exists():
            try:
                mp3.touch(); return mp3.read_bytes(), json.loads(js.read_text("utf-8"))
            except Exception: pass
        kw = dict(rate=f"{rate:+d}%", pitch=f"{pitch:+d}Hz")
        async with self.sem:
            for attempt in range(2):
                try:
                    try: com = edge_tts.Communicate(text, voice, boundary="WordBoundary", **kw)
                    except TypeError: com = edge_tts.Communicate(text, voice, **kw)
                    audio, words = bytearray(), []
                    async for ch in com.stream():
                        if ch["type"] == "audio": audio += ch["data"]
                        elif ch["type"] == "WordBoundary": words.append((ch["offset"] / 10000, ch["text"]))
                    if not audio: raise RuntimeError("пустое аудио")
                    break
                except Exception:
                    if attempt: raise
        try: mp3.write_bytes(bytes(audio)); js.write_text(json.dumps(words), "utf-8")
        except Exception: pass
        return bytes(audio), words

    def sapi_say(self, text):
        """Запасной голос Windows: работает без интернета, если облачная озвучка недоступна."""
        if os.name != "nt": return
        try:
            HOME.mkdir(parents=True, exist_ok=True)
            f = HOME / "sapi.txt"; f.write_text(tts_clean(text), "utf-8")
            vol = int(max(0, min(100, self.mem.cfg["volume"])))
            culture = "ru" if self.mem.cfg.get("ui_lang", "ru") == "ru" else "en"
            ps = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                  f"$s.Volume = {vol}; "
                  f"$v = $s.GetInstalledVoices() | Where-Object {{ $_.VoiceInfo.Culture.Name -like '{culture}*' }} | Select-Object -First 1; "
                  "if ($v) { $s.SelectVoice($v.VoiceInfo.Name) }; "
                  f"$s.Speak([IO.File]::ReadAllText('{f}', [Text.Encoding]::UTF8))")
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], creationflags=0x08000000, timeout=90,
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as ex:
            log_err("sapi", ex)

    def begin(self): self.skip.clear(); self.err = False

    def feed(self, s):
        tokens = re.sub(r"[*_`#]", "", s).split()
        if not tokens: return
        c, fut = self.mem.cfg, None
        txt = tts_clean(s)
        if self.ok and c["tts"] and not self.app.silent and not self.skip.is_set() and re.search(r"\w", txt):
            fut = asyncio.run_coroutine_threadsafe(
                self.synth(txt, VOICES.get(c["voice"], VOICES["Светлана (рус)"]), int(c["rate"]), int(c["pitch"])), self.loop)
        self.q.put(("s", tokens, fut))

    def end(self, card=None):
        done = threading.Event(); self.q.put(("e", card, done)); done.wait()

    def worker(self):
        app, first = self.app, True
        while True:
            kind, a, b = self.q.get()
            try:
                if kind == "e":
                    app.ui(app.put, "\n")
                    if self.err: app.ui(app.put, "(голос недоступен — проверь интернет)\n", "time")
                    if a: app.ui(app.md, a)
                    app.ui(app.put, "\n"); first = True; app.last_end = time.time(); continue
                audio = words = None
                if b is not None:
                    if self.skip.is_set(): b.cancel()
                    else:
                        try: audio, words = b.result(timeout=40)
                        except Exception as ex: self.err = True; log_err("tts", ex)
                if first: app.ui(app.head, app.mem.cfg["name"]); app.set_state("speaking"); first = False
                if audio and not self.skip.is_set(): self.play(a, audio, words)
                else:
                    app.ui(app.put, " ".join(a) + " ", "ai")
                    if audio is None and self.err and b is not None and not self.skip.is_set(): self.sapi_say(" ".join(a))
            except Exception: pass
            finally:
                if kind == "e": b.set()          # поток озвучки не умирает от одной ошибки и никогда не оставляет вызывающего ждать вечно

    def play(self, tokens, audio, words):
        c, n, app = self.mem.cfg, len(tokens), self.app
        sync = bool(c["sync_text"] and words)
        if not sync: app.ui(app.put, " ".join(tokens) + " ", "ai")
        times = [words[min(len(words) - 1, int(i * len(words) / n))][0] for i in range(n)] if sync else []
        for attempt in range(2):
            try:
                pygame.mixer.music.set_volume(max(0, min(1, c["volume"] / 100)))
                pygame.mixer.music.load(io.BytesIO(audio), "mp3"); pygame.mixer.music.play()
                break
            except Exception as ex:
                log_err("play-retry" if attempt == 0 else "play", ex)
                if attempt == 0:
                    try: pygame.mixer.quit(); pygame.mixer.init()      # устройство вывода сменилось (наушники): открываем заново
                    except Exception: pass
                    continue
                self.err = True
                if sync: app.ui(app.put, " ".join(tokens) + " ", "ai")
                return
        t0, i = time.time(), 0
        while not self.skip.is_set():
            if sync:
                pos = pygame.mixer.music.get_pos()
                while i < n and times[i] <= pos + 60: app.ui(app.put, tokens[i] + " ", "ai"); i += 1
            if not pygame.mixer.music.get_busy() and time.time() - t0 > .25: break
            time.sleep(.02)
        pygame.mixer.music.stop()
        if sync and i < n: app.ui(app.put, " ".join(tokens[i:]) + " ", "ai")


# ---------- виджеты ----------
class Bridge(QObject):
    """Переправляет вызовы из рабочих потоков в поток интерфейса."""
    call = Signal(object)

    def __init__(self):
        super().__init__(); self.call.connect(self.run)

    def run(self, fn):
        try: fn()
        except Exception: pass


class Toggle(QAbstractButton):
    def __init__(self, color=VIO):
        super().__init__(); self.col = color; self.setCheckable(True); self.setFixedSize(42, 22)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self.col if self.isChecked() else CARD)); p.drawRoundedRect(0, 0, 42, 22, 11, 11)
        p.setBrush(QColor("#ffffff")); p.drawEllipse(23 if self.isChecked() else 3, 3, 16, 16)


class Orb(QWidget):
    def __init__(self, app):
        super().__init__(); self.app, self.t, self.amp = app, 0.0, 0.05
        self.setFixedHeight(200); self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.timer = QTimer(self); self.timer.timeout.connect(self.step); self.timer.start(33)

    def step(self):
        a = self.app; self.t += 0.033
        tgt = {"idle": .05, "waiting": .05 + a.level * .3, "listening": .08 + a.level * .5, "thinking": .09,
               "speaking": .12 + .05 * math.sin(self.t * 11) + .04 * random.random()}.get(a.state_, .05)
        self.amp += (tgt - self.amp) * .15; self.update()

    def mousePressEvent(self, e): self.app.orb_click()

    def paintEvent(self, e):
        a = self.app; p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx, cy = self.width() / 2, self.height() / 2; R = min(60, self.height() / 2 - 22)
        skin = a.mem.cfg.get("skin", "Волны")
        if skin != "Волны": return self.paint_skin(p, skin, cx, cy, R)
        pk, vi, cn = a.theme
        acc = {"idle": vi, "waiting": vi, "listening": cn, "thinking": vi, "speaking": pk}.get(a.state_, vi)
        sp = 2.6 if a.state_ == "thinking" else 1
        rr = R * 2.1 * (1 + self.amp * .5)
        g = QRadialGradient(cx, cy, rr); c0, c1 = QColor(acc), QColor(acc)
        c0.setAlpha(int(min(255, 90 + self.amp * 500))); c1.setAlpha(0); g.setColorAt(0, c0); g.setColorAt(1, c1)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(g)); p.drawEllipse(QPointF(cx, cy), rr, rr)
        for i, col in enumerate(a.theme):
            path = QPainterPath()
            for k in range(73):
                ang = k / 72 * 2 * math.pi
                n = math.sin(ang * (2 + i) + self.t * 1.4 * sp + i * 2) + math.sin(ang * 3 - self.t * 1.1 * sp)
                r = R * (1 + self.amp * n * .9); x, y = cx + math.cos(ang) * r, cy + math.sin(ang) * r
                if k == 0: path.moveTo(x, y)
                else: path.lineTo(x, y)
            for w, alpha in ((10, 55), (2.6, 255)):
                c = QColor(col); c.setAlpha(alpha); pen = QPen(c, w); pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                p.setPen(pen); p.setBrush(Qt.BrushStyle.NoBrush); p.drawPath(path)


    def paint_skin(self, p, skin, cx, cy, R):
        a = self.app; pk, vi, cn = a.theme
        acc = {"listening": cn, "speaking": pk}.get(a.state_, vi)
        sp = 2.6 if a.state_ == "thinking" else 1
        rr = R * 2.0 * (1 + self.amp * .5)
        g = QRadialGradient(cx, cy, rr); c0, c1 = QColor(acc), QColor(acc)
        c0.setAlpha(int(min(255, 70 + self.amp * 400))); c1.setAlpha(0); g.setColorAt(0, c0); g.setColorAt(1, c1)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(g)); p.drawEllipse(QPointF(cx, cy), rr, rr)
        if skin == "Кольцо":
            for i, col in enumerate(a.theme):
                c = QColor(col); c.setAlpha(255 - i * 55)
                p.setPen(QPen(c, 3.4 - i * .7)); p.setBrush(Qt.BrushStyle.NoBrush)
                r = R * (1 + self.amp * (.6 + .25 * math.sin(self.t * (2 + i) * sp)) + i * .12)
                p.drawEllipse(QPointF(cx, cy), r, r)
        elif skin == "Ядро":
            r = R * (0.72 + self.amp * 0.9)
            g2 = QRadialGradient(cx - r * .3, cy - r * .35, r * 1.5)
            g2.setColorAt(0, QColor("#ffffff")); g2.setColorAt(.3, QColor(cn)); g2.setColorAt(.75, QColor(vi)); g2.setColorAt(1, QColor(pk))
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(g2)); p.drawEllipse(QPointF(cx, cy), r, r)
        elif skin == "Орбита":
            n = 14
            p.setPen(Qt.PenStyle.NoPen)
            for i in range(n):
                ang = i / n * 2 * math.pi + self.t * .9 * sp
                rad = R * (1 + self.amp * math.sin(self.t * 3 + i))
                s = 3.5 + self.amp * 14
                p.setBrush(QBrush(QColor(a.theme[i % 3])))
                p.drawEllipse(QPointF(cx + math.cos(ang) * rad, cy + math.sin(ang) * rad), s, s)
        else:    # Спектр
            n = 56
            for i in range(n):
                ang = i / n * 2 * math.pi
                wave = abs(math.sin(ang * 5 + self.t * 4 * sp) * math.cos(ang * 3 - self.t * 2.3 * sp))
                ln = 4 + R * 0.6 * min(1.0, self.amp * 2.6) * (0.25 + wave)
                pen = QPen(QColor(a.theme[i % 3]), 3.2); pen.setCapStyle(Qt.PenCapStyle.RoundCap); p.setPen(pen)
                p.drawLine(QPointF(cx + math.cos(ang) * (R + 2), cy + math.sin(ang) * (R + 2)),
                           QPointF(cx + math.cos(ang) * (R + 2 + ln), cy + math.sin(ang) * (R + 2 + ln)))


class Entry(QLineEdit):
    def __init__(self, app): super().__init__(); self.app = app

    def keyPressEvent(self, e):
        if e.matches(QKeySequence.StandardKey.Paste) and self.app.paste_media(): return
        super().keyPressEvent(e)


# ---------- приложение ----------
class App(QMainWindow):
    def __init__(self):
        super().__init__()
        self.bridge = Bridge(); self.mem = Memory(); c = self.mem.cfg
        set_ui_lang(c.get("ui_lang", "ru"))
        self.setWindowTitle(c["name"]); self.setMinimumSize(420, 560); self.setAcceptDrops(True)
        if resource("icon.png").exists(): self.setWindowIcon(QIcon(str(resource("icon.png"))))
        self.resize(500, 820)
        self.state_, self.level, self.busy = "idle", 0.0, False
        self.stop_rec = threading.Event(); self.rec = sr.Recognizer(); self.win = None; self._gpu = None
        self.blocks, self.nblk, self.last_code, self.last_ai = {}, 0, "", ""
        self.timers = []
        self.att, self.last_path, self.last_shot = {"img": [], "file": []}, "", ""
        self.silent, self.conv_until, self.last_end = False, 0.0, 0.0
        self.hold, self._werr, self.macro_depth = False, 0.0, 0
        self.stem, self.saved_txt = time.strftime("chat_%Y%m%d_%H%M%S"), ""
        self.pending, self.upd_lock, self._bl = None, threading.Lock(), threading.Lock()
        self.really_quit, self._topmost = False, None
        self.apps = {}
        self.theme = THEMES.get(c["theme"], THEMES["Аврора"])
        if os.name == "nt": threading.Thread(target=lambda: self.apps.update(scan_start_menu()), daemon=True).start()
        self.speaker = Speaker(self)

        central = QWidget(); central.setObjectName("central"); self.setCentralWidget(central)
        root = QVBoxLayout(central); root.setContentsMargins(16, 12, 16, 12); root.setSpacing(8)

        top = QHBoxLayout()
        self.title_l = QLabel(c["name"]); self.title_l.setStyleSheet("font-size:26px;font-weight:700;")
        top.addWidget(self.title_l); top.addStretch()
        self.upd_btn = QPushButton("⬆ Обновить"); self.upd_btn.setObjectName("accent"); self.upd_btn.hide()
        self.upd_btn.clicked.connect(self.btn_update); top.addWidget(self.upd_btn)
        gear = QPushButton("⚙"); gear.setObjectName("icon"); gear.clicked.connect(self.open_settings); top.addWidget(gear)
        self.vmenu = QComboBox(); self.vmenu.addItems(list(VOICES)); self.vmenu.setFixedWidth(178)
        self.vmenu.setCurrentText(c["voice"] if c["voice"] in VOICES else "Светлана (рус)")
        self.vmenu.currentTextChanged.connect(lambda v: self.cfg_set("voice", v)); top.addWidget(self.vmenu)
        root.addLayout(top)

        self.orb = Orb(self); root.addWidget(self.orb)
        self.status = QLabel(""); self.status.setAlignment(Qt.AlignmentFlag.AlignCenter); self.status.setStyleSheet(f"color:{MUTE};font-size:14px;")
        root.addWidget(self.status)

        self.fbar = QFrame(); self.fbar.setObjectName("findbar"); fl = QHBoxLayout(self.fbar); fl.setContentsMargins(8, 6, 8, 6)
        self.fent = QLineEdit(); self.fent.setPlaceholderText("Поиск по чату (Enter — дальше, Esc — закрыть)"); fl.addWidget(self.fent)
        fx = QPushButton("✕"); fx.setObjectName("icon"); fx.setFixedHeight(28); fx.clicked.connect(self.close_find); fl.addWidget(fx)
        self.fent.textChanged.connect(self.find_update); self.fent.returnPressed.connect(self.find_next); self.fbar.hide()
        root.addWidget(self.fbar)

        self.tx = QTextBrowser(); self.tx.setOpenLinks(False); self.tx.setOpenExternalLinks(False)
        self.tx.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu); self.tx.customContextMenuRequested.connect(self.ctx_menu)
        self.tx.anchorClicked.connect(self.anchor_click); self.tx.document().setDocumentMargin(10)
        pal = self.tx.palette(); pal.setColor(QPalette.ColorRole.Link, QColor("#7cd4ff")); self.tx.setPalette(pal)
        self._cos = QTimer(self); self._cos.setSingleShot(True); self._cos.setInterval(250); self._cos.timeout.connect(self.copy_sel)
        self.tx.copyAvailable.connect(lambda ok: ok and self.mem.cfg["copy_on_select"] and self._cos.start())
        root.addWidget(self.tx, 1)

        self.abar = QFrame(); self.abar.setObjectName("abar"); QVBoxLayout(self.abar).setContentsMargins(8, 6, 8, 6)
        self.abar.hide(); root.addWidget(self.abar)

        row = QHBoxLayout(); row.setSpacing(8)
        self.entry = Entry(self); self.entry.setPlaceholderText("Напиши команду, вопрос или вставь фото (Ctrl+V)")
        self.entry.returnPressed.connect(self.on_enter); row.addWidget(self.entry, 1)
        clip = QPushButton("📎"); clip.setObjectName("icon"); clip.setFixedHeight(42); clip.clicked.connect(self.pick_files); row.addWidget(clip)
        sp = QPushButton("Говорить"); sp.setObjectName("accent"); sp.setFixedHeight(42); sp.clicked.connect(self.start_voice); row.addWidget(sp)
        sk = QPushButton("Пропустить"); sk.setFixedHeight(42); sk.clicked.connect(self.do_skip); row.addWidget(sk)
        root.addLayout(row)

        box, self.auto_t, _ = self.toggle_row("Диалог без нажатий", VIO, c["auto"], lambda v: self.cfg_set("auto", bool(v)))
        root.addWidget(box)
        box, self.wake_t, self.wake_l = self.toggle_row(f"Отзываться на имя «{c['name']}»", CYAN, c["wake"], self.toggle_wake)
        root.addWidget(box)

        QShortcut(QKeySequence.StandardKey.Find, self, self.open_find)
        QShortcut(QKeySequence("Ctrl+L"), self, self.clear_chat)
        QShortcut(QKeySequence("Escape"), self, self.on_escape)
        self.setStyleSheet(QSS); self.setup_tags(int(c["font_size"])); self.apply_ui()

        self.tray = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = QSystemTrayIcon(self.windowIcon(), self); self.tray.setToolTip(c["name"])
            m = QMenu(); a1 = QAction(tr("Открыть"), self); a1.triggered.connect(self.show_front); m.addAction(a1)
            a2 = QAction(tr("Выход"), self); a2.triggered.connect(self.quit_app); m.addAction(a2)
            self.tray.setContextMenu(m); self._tray_menu = m
            self.tray.activated.connect(lambda r: r == QSystemTrayIcon.ActivationReason.Trigger and self.show_front()); self.tray.show()

        name = next((f[6:] for f in self.mem.d["facts"] if f.lower().startswith("зовут ")), "")
        if c["restore_chat"]: self.restore_last()
        self.head(c["name"]); self.put(f"Привет{', ' + name if name else ''}! Спроси что угодно или скажи «что ты умеешь».\n\n", "ai")
        self.show_whatsnew()
        self.set_state("idle"); QTimer.singleShot(2000, self.autosave_tick)
        threading.Thread(target=self.wake_loop, daemon=True).start()
        threading.Thread(target=self.update_loop, daemon=True).start()
        threading.Thread(target=self.hotkey_loop, daemon=True).start()
        self.remote_srv, self.remote_code, self._pair_fail = None, None, {}
        if c.get("remote_on"): QTimer.singleShot(1500, self.remote_start)
        self.tg_gen, self.tg_code, self.tg_map, self.tg_seq = 0, None, {}, 0
        self.plugins, self.plugin_err = {}, {}
        QTimer.singleShot(2500, self.plugin_load_all)
        if c.get("tg_on"): QTimer.singleShot(2000, self.tg_start)
        retranslate(self)

    # ---------- горячая клавиша, «что нового», перезапуск, музыка ----------
    def hotkey_loop(self):
        """Глобальная горячая клавиша: работает, даже когда окно Новы свёрнуто или спрятано в трей."""
        if os.name != "nt" or not self.mem.cfg.get("hotkey_on", True): return
        spec = str(self.mem.cfg.get("hotkey", "ctrl+alt+space")).lower().replace(" ", "")
        mods, key = 0x4000, None            # MOD_NOREPEAT
        for part in spec.split("+"):
            if part in ("ctrl", "control"): mods |= 2
            elif part == "alt": mods |= 1
            elif part == "shift": mods |= 4
            elif part in ("win", "windows"): mods |= 8
            else: key = vk_of(part)
        if not key or not (mods & 0xF): return
        try:
            u = ctypes.windll.user32
            self._hk_tid = ctypes.windll.kernel32.GetCurrentThreadId()
            if not u.RegisterHotKey(None, 0x4E56, mods, key):
                self.ui(self.put, f"Горячая клавиша {spec} занята другой программой. Выбери другую в настройках.\n\n", "time"); return
            try:
                from ctypes import wintypes
                msg = wintypes.MSG()
                while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                    if msg.message == 0x0312 and msg.wParam == 0x4E56: self.ui(self.hotkey_pressed)
            finally:
                u.UnregisterHotKey(None, 0x4E56)
        except Exception as ex:
            log_err("hotkey", ex)

    def hotkey_pressed(self):
        threading.Thread(target=self.chime, daemon=True).start()
        self.orb_click()

    def save_whatsnew(self, info):
        try:
            HOME.mkdir(parents=True, exist_ok=True)
            (HOME / "whatsnew.json").write_text(json.dumps({"version": info.get("version"), "notes": info.get("notes") or ""}, ensure_ascii=False), "utf-8")
        except Exception as ex:
            log_err("whatsnew", ex)

    def show_whatsnew(self):
        f = HOME / "whatsnew.json"
        try:
            if not f.exists(): return
            d = json.loads(f.read_text("utf-8"))
            if vtuple(d.get("version", "")) > vtuple(VERSION): return      # обновление не дошло: оставляем на потом
            if vtuple(d.get("version", "")) == vtuple(VERSION):
                notes = (d.get("notes") or "").strip() or "- Мелкие улучшения и исправления"
                self.md(f"**Что нового в версии {VERSION}**\n" + notes)
            f.unlink(missing_ok=True)
        except Exception as ex:
            log_err("whatsnew", ex)

    def restart_app(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("_MEI", "_PYI"))}
        env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
        cmd = [str(SELF), "--restarted"] if FROZEN else [sys.executable, str(SELF), "--restarted"]
        try:
            subprocess.Popen(cmd, env=env, cwd=str(SELF.parent), close_fds=True, creationflags=0x00000208 if os.name == "nt" else 0,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as ex:
            log_err("restart", ex); return
        self.quit_app()

    def now_playing(self):
        for ttl, exe in proc_windows():
            if exe.lower() == "spotify.exe" and " - " in ttl and ttl.strip() not in ("Spotify", "Spotify Free", "Spotify Premium"):
                return f"Сейчас играет в Spotify: {ttl.strip()}."
        for ttl, exe in proc_windows():
            if m := re.match(r"(.+?) - YouTube(?: Music)?(?: - .+)?$", ttl):
                return f"На YouTube: {m[1].strip()}."
        return "Не вижу, что сейчас играет: нужен открытый Spotify или вкладка YouTube."

    def extra_music(self, t, raw):
        """Музыка: что играет, поиск в Spotify и на YouTube. Пауза, следующий и предыдущий трек обрабатывает extra()."""
        if os.name != "nt": return None
        if re.search(r"что\s+(?:сейчас\s+)?играет|что\s+за\s+(?:песня|трек|музыка)|какая\s+(?:сейчас\s+)?(?:песня|музыка)|название\s+(?:песни|трека)", t):
            return self.now_playing()
        m = re.match(r"(?:включи|поставь|запусти|найди)\s+(.+?)\s+(?:в|на|через)\s+(?:спотифай|спотифае|спотике|спотик|spotify)$", t) \
            or re.match(r"(?:спотифай|spotify)[, ]+(?:включи|найди|поставь)\s+(.+)", t)
        if m:
            q = m[1].strip()
            try: os.startfile("spotify:search:" + quote(q))
            except Exception: webbrowser.open("https://open.spotify.com/search/" + quote(q))
            return f"Ищу в Spotify: {q}."
        if m := re.match(r"(?:включи|поставь|запусти)\s+(.+?)\s+(?:в|на)\s+(?:ютубе|ютуб|youtube)(?:\s+музык\w+)?$", t):
            webbrowser.open("https://www.youtube.com/results?search_query=" + quote(m[1])); return f"Включаю: {m[1]}."
        return None

    def recognize(self, audio, lang):
        try:
            return recognize_pcm(audio, lang)
        except sr.UnknownValueError:
            raise
        except Exception as ex:
            log_err("recognize-pcm", ex)
            try: return self.rec.recognize_google(audio, language=lang)      # старый способ (через flac) как запасной
            except (sr.UnknownValueError, sr.RequestError): raise
            except Exception as ex2:
                log_err("recognize-flac", ex2); raise sr.RequestError(str(ex2))

    # ---------- пульт для телефона ----------
    def remote_port(self):
        try: return max(1024, min(65535, int(self.mem.cfg.get("remote_port", 8765))))
        except Exception: return 8765

    def remote_start(self):
        if self.remote_srv is not None: return
        try:
            srv = make_remote_server(self, self.remote_port())
        except Exception as ex:
            log_err("remote-start", ex)
            self.ui(self.put, f"Пульт не запустился: порт {self.remote_port()} занят или закрыт ({ex}). Смени порт в настройках.\n\n", "time"); return
        self.remote_srv = srv
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.ui(self.put, f"Пульт включён: http://{lan_ip()}:{self.remote_port()}\n\n", "time")

    def remote_stop(self):
        srv, self.remote_srv = self.remote_srv, None
        if srv: threading.Thread(target=lambda: (srv.shutdown(), srv.server_close()), daemon=True).start()

    def toggle_remote(self, on):
        self.cfg_set("remote_on", bool(on))
        (self.remote_start if on else self.remote_stop)()

    def remote_device(self, token):
        if not token: return None
        h = hashlib.sha256(token.encode("utf-8")).hexdigest().encode()
        for d in self.mem.d.get("remote_devices", []):
            if hmac.compare_digest(d["hash"].encode(), h):
                d["last"] = time.strftime("%d.%m %H:%M"); return d
        return None

    def remote_pair(self, ip, code, name):
        now = time.time()
        fails, until = self._pair_fail.get(ip, (0, 0))
        if until > now: return 429, {"error": "Слишком много попыток. Подожди минуту."}
        cur = self.remote_code
        if not cur or now > cur["exp"]:
            return 400, {"error": "Код устарел. Нажми «Показать код подключения» в Нове."}
        if not hmac.compare_digest(str(code).encode("utf-8"), cur["code"].encode()):
            fails += 1; self._pair_fail[ip] = (fails, now + 60 if fails >= 5 else 0)
            cur["fails"] += 1
            if cur["fails"] >= 8: self.remote_code = None
            return 403, {"error": "Неверный код."}
        if not self.is_pro() and len(self.mem.d.get("remote_devices", [])) >= 2:
            return 402, {"error": "Без Pro можно подключить 2 телефона. Отзови лишний в настройках Новы или оформи подписку."}
        token = secrets.token_urlsafe(32)
        name = (name or "Телефон").strip()[:40] or "Телефон"
        with self.mem.lock:
            devs = self.mem.d.setdefault("remote_devices", [])
            devs.append({"name": name, "hash": hashlib.sha256(token.encode("utf-8")).hexdigest(),
                         "added": time.strftime("%d.%m %H:%M"), "last": time.strftime("%d.%m %H:%M")})
            self.mem.d["remote_devices"] = devs[-10:]
        self.mem.save(); self.remote_code = None; self._pair_fail.pop(ip, None)
        self.ui(self.put, f"📱 Подключён телефон: {name}\n\n", "time")
        return 200, {"token": token, "name": self.mem.cfg["name"]}

    def remote_revoke(self, h, dlg=None):
        with self.mem.lock:
            self.mem.d["remote_devices"] = [d for d in self.mem.d.get("remote_devices", []) if d["hash"] != h]
        self.mem.save()
        if dlg is not None: dlg.close()
        self.flash("Устройство отключено", 2500)

    def remote_cmd(self, text, speak=False):
        """Команда с телефона: проходит тот же путь, что и голос, но опасные действия закрыты."""
        text = (text or "").strip()[:500]
        if not text: return {"reply": "", "details": ""}
        ru = en_to_ru(text) if UI_LANG == "en" else text
        if REMOTE_DENY.search(ru) or REMOTE_DENY.search(text):
            return {"reply": "Это нельзя делать с пульта, только на самом компьютере.", "details": ""}
        if not self.take():
            return {"reply": "Я сейчас занята, повтори через секунду.", "details": ""}
        _TL.remote = True; self.silent = not speak
        prev, self.last_ai = self.last_ai, ""
        try:
            self.ui(self.user_msg, "📱 " + text); self.mem.request(text); self.set_state("thinking")
            res = self.route(text)
            reply = details = ""
            if isinstance(res, tuple):
                reply, details = tr(str(res[0])), tr(str(res[1] or "")); self.say(*res)
            elif res:
                reply = tr(str(res)); self.say(res)
            else:
                full = self.last_ai
                m = DETAILS_RE.search(full)
                reply = (full[:m.start()] if m else full).strip()
                details = full[m.end():].strip(" -\n") if m else ""
            if not self.last_ai: self.last_ai = prev
            return {"reply": reply, "details": details}
        except Exception as ex:
            log_err("remote-cmd", ex); return {"reply": "Ошибка: " + str(ex)[:200], "details": ""}
        finally:
            _TL.remote = False; self.silent = False; self.release()
            self.set_state("waiting" if self.mem.cfg["wake"] else "idle")

    def remote_action(self, a):
        c = self.mem.cfg
        if os.name != "nt": return "Работает только в Windows."
        if a == "lock": ctypes.windll.user32.LockWorkStation(); return "Заблокировано."
        if a == "sleep":
            if not c["allow_power"]: return "Сон выключен в настройках Новы."
            subprocess.Popen(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"]); return "Засыпаю."
        if not c["allow_control"]: return "Управление выключено в настройках Новы."
        acts = {"playpause": lambda: self.press_key(0xB3), "next": lambda: self.press_key(0xB0), "prev": lambda: self.press_key(0xB1),
                "volup": lambda: self.press_key(0xAF, 5), "voldown": lambda: self.press_key(0xAE, 5), "mute": lambda: self.press_key(0xAD),
                "showdesktop": lambda: key_combo(0x5B, 0x44), "taskview": lambda: key_combo(0x5B, 0x09),
                "desk_next": lambda: self.desk(1), "desk_prev": lambda: self.desk(-1)}
        if a not in acts: return "Такого действия нет."
        acts[a](); return "Готово."

    def remote_mouse(self, b):
        if not self.mem.cfg["allow_control"]: return "Управление выключено в настройках Новы."
        w, h = screen_size()
        if "fx" in b:
            mouse_move(int(max(0, min(1, float(b["fx"]))) * (w - 1)), int(max(0, min(1, float(b["fy"]))) * (h - 1)))
        if "dx" in b:
            x, y = mouse_pos()
            mouse_move(max(0, min(w - 1, x + int(float(b["dx"])))), max(0, min(h - 1, y + int(float(b.get("dy", 0))))))
        if b.get("scroll"): mouse_wheel(-int(max(-30, min(30, float(b["scroll"])))) * 120)
        cl = b.get("click")
        if cl == "left": mouse_click()
        elif cl == "right": mouse_click("right")
        elif cl == "double": mouse_click("left", 2)
        return "ok"

    def remote_key(self, b):
        if not self.mem.cfg["allow_control"]: return "Управление выключено в настройках Новы."
        keys = {"enter": 0x0D, "backspace": 0x08, "esc": 0x1B, "tab": 0x09, "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27,
                "delete": 0x2E, "space": 0x20}
        if b.get("key") in keys: key_combo(keys[b["key"]])
        if b.get("text"): send_text(str(b["text"])[:300])
        return "ok"

    def remote_clip(self, text):
        text = text[:5000]
        if text: self.on_main(lambda: self.copy_text(text))
        return "ok"

    def remote_open(self, url):
        url = url.strip()[:2000]
        if not re.match(r"https?://[^\s]+$", url, re.I): return "Нужна ссылка вида https://..."
        webbrowser.open(url); return "Открываю на компьютере."

    def remote_status(self):
        vm = psutil.virtual_memory(); disk = psutil.disk_usage(os.path.abspath(os.sep)); bat = psutil.sensors_battery()
        return {"name": self.mem.cfg["name"], "version": VERSION, "state": self.state_, "state_text": tr({"idle": "ждёт", "waiting": "слушает", "listening": "слушает", "thinking": "думает", "speaking": "говорит"}.get(self.state_, "")),
                "mac": my_mac(), "pro": self.is_pro(), "cpu": round(psutil.cpu_percent(interval=None)), "ram": round(vm.percent), "disk_free": round(disk.free / 1e9),
                "battery": round(bat.percent) if bat else None, "charging": bool(bat and bat.power_plugged)}

    def remote_screen(self, width=900):
        from PIL import ImageGrab
        im = ImageGrab.grab().convert("RGB")
        if im.width > width: im = im.resize((width, max(1, int(im.height * width / im.width))))
        buf = io.BytesIO(); im.save(buf, "JPEG", quality=60)
        return buf.getvalue()

    def show_pair_dialog(self):
        if not self.mem.cfg.get("remote_on"):
            self.flash("Сначала включи пульт переключателем выше", 3500); return
        self.remote_start()
        code = f"{secrets.randbelow(10 ** 6):06d}"
        self.remote_code = {"code": code, "exp": time.time() + 300, "fails": 0}
        url = f"http://{lan_ip()}:{self.remote_port()}/"
        d = QDialog(self); d.setWindowTitle("Подключение телефона"); d.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        lay = QVBoxLayout(d); lay.setContentsMargins(22, 18, 22, 18); lay.setSpacing(10)
        head = QLabel("Телефон и компьютер должны быть в одной сети Wi-Fi.\nНаведи камеру телефона на QR-код или открой в браузере адрес ниже и введи код.")
        head.setWordWrap(True); lay.addWidget(head)
        qr = QLabel(); qr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        try:
            import qrcode
            from PySide6.QtGui import QPixmap
            im = qrcode.make(f"{url}?pair={code}").get_image().convert("RGB").resize((240, 240))
            qr.setPixmap(QPixmap.fromImage(QImage(im.tobytes(), 240, 240, 720, QImage.Format.Format_RGB888).copy()))
        except Exception as ex:
            log_err("qr", ex); qr.setText("(QR-код недоступен: используй адрес и код ниже)")
        lay.addWidget(qr)
        info = QLabel(f"Адрес: {url}\nКод: {code}   (действует 5 минут, одноразовый)")
        info.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse); info.setStyleSheet("font-size:15px;font-weight:600;"); lay.addWidget(info)
        devs = self.mem.d.get("remote_devices", [])
        lay.addWidget(QLabel("Подключённые телефоны:" if devs else "Подключённых телефонов пока нет."))
        for dv in list(devs):
            row = QHBoxLayout(); row.addWidget(QLabel(f"{dv['name']} · {dv.get('last', dv['added'])}"), 1)
            b = QPushButton("Отозвать"); b.setObjectName("chip"); b.clicked.connect(lambda _=False, h=dv["hash"]: self.remote_revoke(h, d))
            row.addWidget(b); lay.addLayout(row)
        warn = QLabel("Пульт работает только в домашней сети. Не включай его в общественных сетях: связь не шифруется.")
        warn.setWordWrap(True); warn.setStyleSheet(f"color:{MUTE};"); lay.addWidget(warn)
        retranslate(d); self._pair_dlg = d; d.show()

    # ---------- загрузка файла с телефона ----------
    def remote_upload(self, name, data_b64):
        import binascii
        try: blob = base64.b64decode(data_b64, validate=True)
        except (binascii.Error, ValueError): return "Файл не удалось прочитать."
        if len(blob) > 15 * 1024 * 1024: return "Файл больше 15 МБ."
        d = Path(self.mem.cfg["work_dir"]) / "Из телефона"; d.mkdir(parents=True, exist_ok=True)
        p = unique_path(d / safe_name(os.path.basename(name or "файл")))
        p.write_bytes(blob); self.last_path = str(p)
        self.ui(self.put, f"📱 Получен файл: {p.name}\n\n", "time")
        return f"Сохранено на ПК: {p.name}"

    # ---------- Telegram: управление из любой точки ----------
    def tg_token(self):
        return str(self.mem.cfg.get("tg_token", "")).strip()

    def tg_call(self, method, params=None, files=None, timeout=15):
        tok = self.tg_token()
        if not tok: raise RuntimeError("не указан токен бота")
        try:
            if files: r = requests.post(f"{TG_API}/bot{tok}/{method}", data=params or {}, files=files, timeout=max(timeout, 60))
            else: r = requests.post(f"{TG_API}/bot{tok}/{method}", json=params or {}, timeout=timeout)
            return r.json()
        except requests.RequestException as ex:
            raise RuntimeError(tg_clean(ex))

    def tg_start(self):
        if not self.tg_token():
            self.ui(self.put, "Telegram: вставь токен бота в настройках.\n\n", "time"); return
        self.tg_gen += 1
        threading.Thread(target=self.tg_loop, args=(self.tg_gen,), daemon=True).start()

    def tg_stop(self): self.tg_gen += 1

    def toggle_tg(self, on):
        self.cfg_set("tg_on", bool(on))
        (self.tg_start if on else self.tg_stop)()

    def tg_loop(self, gen):
        offset, wait = 0, 2
        if self.mem.cfg.get("tg_hello", True): self.tg_notify("🟢 Нова запущена на компьютере.")
        while gen == self.tg_gen:
            try:
                data = self.tg_call("getUpdates", {"timeout": 25, "offset": offset, "allowed_updates": ["message", "callback_query"]}, timeout=40)
                if not data.get("ok"):
                    code = data.get("error_code")
                    if code == 401:
                        self.ui(self.put, "Telegram: токен бота не подошёл. Проверь его в настройках.\n\n", "time"); return
                    if code == 409: time.sleep(10); continue
                    raise RuntimeError(str(data)[:200])
                wait = 2
                for u in data.get("result", []):
                    offset = u["update_id"] + 1
                    threading.Thread(target=self.tg_handle, args=(u,), daemon=True).start()
            except Exception as ex:
                log_err("tg-loop", RuntimeError(tg_clean(ex)))
                time.sleep(wait); wait = min(60, wait * 2)

    def tg_send(self, chat, text, kb=None):
        text = (text or "").strip() or "Готово."
        chunks = [text[i:i + 3900] for i in range(0, len(text), 3900)]
        for i, ch in enumerate(chunks):
            p = {"chat_id": chat, "text": ch}
            if kb and i == len(chunks) - 1: p["reply_markup"] = {"inline_keyboard": kb}
            self.tg_call("sendMessage", p)

    def tg_notify(self, text):
        """Напоминания и сообщения от Новы приходят и в Telegram (если он подключён)."""
        owner = self.mem.cfg.get("tg_owner")
        if not (self.mem.cfg.get("tg_on") and owner and self.tg_token()): return

        def go():
            try: self.tg_send(owner, text)
            except Exception as ex: log_err("tg-notify", RuntimeError(tg_clean(ex)))
        threading.Thread(target=go, daemon=True).start()

    def tg_pair(self, chat, uid, text):
        if not text.startswith("/start"): return
        cur, parts = self.tg_code, text.split()
        if not cur or time.time() > cur["exp"]:
            self.tg_send(chat, "Нет активного кода. Нажми «Подключить Telegram» в настройках Новы и отправь /start КОД."); return
        if len(parts) < 2 or not hmac.compare_digest(parts[1].encode("utf-8"), cur["code"].encode()):
            cur["fails"] += 1
            if cur["fails"] >= 5: self.tg_code = None
            self.tg_send(chat, "Неверный код."); return
        self.tg_code = None; self.cfg_set("tg_owner", uid)
        self.ui(self.put, "✈️ Telegram подключён.\n\n", "time")
        self.tg_send(chat, "✅ Подключено. Теперь я отвечаю только тебе.\nПиши команды текстом, как Нове на компьютере, или жми кнопки.", tg_kb())

    def tg_handle(self, u):
        try:
            c = self.mem.cfg
            cb = u.get("callback_query")
            if cb:
                self.tg_call("answerCallbackQuery", {"callback_query_id": cb["id"]})
                if cb["from"]["id"] == c.get("tg_owner") and cb.get("message"):
                    self.tg_action(cb["message"]["chat"]["id"], cb.get("data", ""))
                return
            m = u.get("message")
            if not m or m["chat"].get("type") != "private": return
            chat, uid, text = m["chat"]["id"], m["from"]["id"], (m.get("text") or "").strip()
            owner = c.get("tg_owner") or 0
            if not owner: self.tg_pair(chat, uid, text); return
            if uid != owner: return
            low = text.lower()
            if m.get("document") or m.get("photo"): self.tg_receive(chat, m); return
            if low in ("/start", "/menu", "меню"): self.tg_send(chat, "Что сделать?", tg_kb()); return
            if low in ("/help", "помощь"):
                self.tg_send(chat, "Пиши команды как Нове: «таймер на 10 минут», «открой дискорд», любой вопрос.\n/menu: кнопки\n/screen: скриншот\n/status: состояние ПК\n"
                                   "«пришли файл отчёт»: файл с компьютера\n/files: просмотр папок (Pro)\n/proc: процессы (Pro)\n/macros: сценарии\n/clip и /copy текст: буфер обмена ПК\n""/bright 50: яркость\n/ping: проверка связи\nФото и файлы, которые ты пришлёшь, сохранятся на ПК.", tg_kb()); return
            if low in ("/screen", "экран", "скриншот", "покажи экран"): self.tg_screen(chat); return
            if low in ("/status", "статус"): self.tg_status(chat); return
            if low in ("/files", "файлы"): self.tg_files(chat); return
            if low in ("/proc", "/procs", "процессы"): self.tg_procs(chat); return
            if low in ("/macros", "сценарии"): self.tg_macros(chat); return
            if low in ("/plugins", "плагины"): self.tg_plugins(chat); return
            if low in ("/clip", "буфер"): self.tg_action(chat, "s:clip"); return
            if low.startswith("/copy"):
                txt = text[5:].strip()
                if not txt: self.tg_send(chat, "Напиши так: /copy текст, который положить в буфер ПК"); return
                self.on_main(lambda: self.copy_text(txt[:5000])); self.tg_send(chat, "Скопировано в буфер обмена ПК."); return
            if low in ("/ping", "пинг"):
                self.tg_send(chat, f"🟢 Нова онлайн. Компьютер работает {(time.time() - psutil.boot_time()) / 3600:.1f} ч."); return
            if mm := re.match(r"/bright(?:ness)?\s+(\d{1,3})$", low):
                self.tg_send(chat, self.remote_cmd(f"яркость {mm[1]}", False)["reply"] or "Готово."); return
            if low in ("/lock", "заблокируй"): self.tg_send(chat, self.remote_action("lock")); return
            if low in ("/mute",): self.tg_send(chat, self.remote_action("mute")); return
            if mm := re.match(r"(?:пришли|отправь|скинь|send)\s+(?:мне\s+)?(?:файл|file)\s+(.+)$", text, re.I):
                self.tg_send_file(chat, mm[1].strip().strip('"«»')); return
            if not text: return
            self.tg_call("sendChatAction", {"chat_id": chat, "action": "typing"})
            res = self.remote_cmd(text, False)
            out = res["reply"] or "Готово."
            if res.get("details"): out += "\n\n" + res["details"].replace("**", "").replace("`", "")
            self.tg_send(chat, out)
        except Exception as ex:
            log_err("tg-handle", RuntimeError(tg_clean(ex)))

    def tg_action(self, chat, data):
        kind, _, val = data.partition(":")
        if kind == "a": self.tg_send(chat, self.remote_action(val))
        elif data == "s:screen": self.tg_screen(chat)
        elif data == "s:status": self.tg_status(chat)
        elif data == "s:sleep": self.tg_send(chat, "Точно перевести компьютер в сон?", tg_kb([[("Да, спать", "a:sleep"), ("Отмена", "s:cancel")]]))
        elif data == "s:cancel": self.tg_send(chat, "Отменено.")
        elif data == "s:clip":
            txt = (self.on_main(self.clip) or "").strip()[:3500]
            self.tg_send(chat, ("📋 Буфер ПК:\n" + txt) if txt else "Буфер обмена пуст.")
        elif data == "s:macros": self.tg_macros(chat)
        elif kind == "p" and val.isdigit():
            ent = self.tg_map.get(int(val))
            if ent:
                res = self.remote_cmd(ent[1], False)
                self.tg_send(chat, (res["reply"] or "Готово.") + ("\n\n" + res["details"].replace("**", "").replace("`", "") if res.get("details") else ""))
        elif data == "s:files": self.tg_files(chat)
        elif data == "s:proc": self.tg_procs(chat)
        elif kind == "f" and val.isdigit(): self.tg_file_cb(chat, int(val))
        elif kind == "m" and val.isdigit():
            ent = self.tg_map.get(int(val))
            if ent:
                res = self.remote_cmd(ent[1], False)
                self.tg_send(chat, (res["reply"] or "Готово.") + ("\n\n" + res["details"].replace("**", "").replace("`", "") if res.get("details") else ""))
        elif kind == "k" and val.isdigit():
            ent = self.tg_map.get(int(val))
            if ent: self.tg_send(chat, f"Закрыть {ent[1]}?", [[{"text": "Да, закрыть", "callback_data": f"K:{val}"}, {"text": "Отмена", "callback_data": "s:cancel"}]])
        elif kind == "K" and val.isdigit():
            ent = self.tg_map.get(int(val))
            if not self.is_pro(): self.tg_send(chat, PRO_TEXT)
            elif ent: self.tg_send(chat, self.remote_kill(ent[1]))

    def tg_screen(self, chat):
        self.tg_call("sendChatAction", {"chat_id": chat, "action": "upload_photo"})
        self.tg_call("sendPhoto", {"chat_id": chat, "reply_markup": json.dumps({"inline_keyboard": [[{"text": "🔄 Обновить", "callback_data": "s:screen"}]]})},
                     files={"photo": ("screen.jpg", self.remote_screen(1280), "image/jpeg")})

    def tg_status(self, chat):
        s = self.remote_status()
        t = f"💻 {s['name']} {s['version']}\nПроцессор {s['cpu']}% · память {s['ram']}% · диск свободно {s['disk_free']} ГБ"
        if s["battery"] is not None: t += f"\nБатарея {s['battery']}%" + (" (заряжается)" if s["charging"] else "")
        self.tg_send(chat, t)

    def tg_send_file(self, chat, name):
        if not name or os.path.isabs(name) or re.search(r"[\\/:]|\.\.", name):
            self.tg_send(chat, "Укажи только имя файла, без пути."); return
        fs = self.find_files(name, limit=5)
        p = fs[0] if fs else None
        if not p or not os.path.isfile(p): self.tg_send(chat, "Файл не нашла."); return
        if os.path.getsize(p) > 49 * 1024 * 1024: self.tg_send(chat, "Файл больше 50 МБ, Telegram не пропустит."); return
        self.tg_call("sendChatAction", {"chat_id": chat, "action": "upload_document"})
        with open(p, "rb") as f:
            self.tg_call("sendDocument", {"chat_id": chat}, files={"document": (Path(p).name, f)})

    def tg_receive(self, chat, m):
        doc = m.get("document")
        if doc: fid, name, size = doc["file_id"], doc.get("file_name") or "файл", doc.get("file_size", 0)
        else:
            ph = m["photo"][-1]; fid, name, size = ph["file_id"], time.strftime("фото_%Y%m%d_%H%M%S.jpg"), ph.get("file_size", 0)
        if size > 20 * 1024 * 1024: self.tg_send(chat, "Telegram не отдаёт ботам файлы больше 20 МБ."); return
        info = self.tg_call("getFile", {"file_id": fid})
        if not info.get("ok"): self.tg_send(chat, "Не получилось получить файл."); return
        try:
            r = requests.get(f"{TG_API}/file/bot{self.tg_token()}/{info['result']['file_path']}", timeout=60); r.raise_for_status()
        except requests.RequestException as ex:
            raise RuntimeError(tg_clean(ex))
        d = Path(self.mem.cfg["work_dir"]) / "Из Telegram"; d.mkdir(parents=True, exist_ok=True)
        p = unique_path(d / safe_name(name)); p.write_bytes(r.content); self.last_path = str(p)
        self.ui(self.put, f"✈️ Получен файл из Telegram: {p.name}\n\n", "time")
        self.tg_send(chat, f"Сохранено на ПК: {p.name}")

    def show_tg_dialog(self):
        if not self.tg_token(): self.flash("Сначала вставь токен бота", 3500); return
        if not self.mem.cfg.get("tg_on"): self.flash("Сначала включи переключатель Telegram", 3500); return

        def work():
            try: uname = self.tg_call("getMe")["result"]["username"]
            except Exception as ex:
                self.ui(self.put, f"Telegram: токен не подошёл ({ex}).\n\n", "time"); return
            self.tg_code = {"code": f"{secrets.randbelow(10 ** 6):06d}", "exp": time.time() + 600, "fails": 0}
            self.ui(self.tg_dialog, uname, self.tg_code["code"])
        threading.Thread(target=work, daemon=True).start()

    def tg_dialog(self, uname, code):
        d = QDialog(self); d.setWindowTitle("Подключение Telegram"); d.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        lay = QVBoxLayout(d); lay.setContentsMargins(22, 18, 22, 18); lay.setSpacing(10)
        lay.addWidget(QLabel("1) Открой в Telegram своего бота:"))
        a = QLabel(f"@{uname}"); a.setStyleSheet("font-size:16px;font-weight:600;"); a.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse); lay.addWidget(a)
        lay.addWidget(QLabel("2) Отправь ему это сообщение (код действует 10 минут):"))
        c = QLabel(f"/start {code}"); c.setStyleSheet("font-size:20px;font-weight:700;"); c.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse); lay.addWidget(c)
        owner = self.mem.cfg.get("tg_owner")
        lay.addWidget(QLabel("Сейчас бот привязан к одному владельцу." if owner else "Владелец пока не привязан."))
        b = QPushButton("Забыть владельца (отвязать)")
        b.clicked.connect(lambda: (self.cfg_set("tg_owner", 0), self.flash("Владелец отвязан", 2500), d.close())); lay.addWidget(b)
        w = QLabel("Бот отвечает только тебе. Команды и скриншоты проходят через серверы Telegram. Токен бота никому не показывай.")
        w.setWordWrap(True); w.setStyleSheet(f"color:{MUTE};"); lay.addWidget(w)
        retranslate(d); self._tg_dlg = d; d.show()

    # ---------- Pro, файлы, процессы, программы ----------
    def is_pro(self):
        return license_check(self.mem.cfg.get("license", ""))[0]

    def fs_roots(self):
        return [("Рабочая папка Новы", Path(self.mem.cfg["work_dir"])), ("Рабочий стол", known_dir("Desktop")), ("Документы", known_dir("Documents")),
                ("Загрузки", known_dir("Downloads")), ("Картинки", known_dir("Pictures"))]

    def fs_resolve(self, root, rel):
        """Безопасно превращает (номер папки, относительный путь) в путь внутри разрешённых папок. Иначе None."""
        try: base = self.fs_roots()[int(root)][1].resolve()
        except Exception: return None
        try:
            t = (base / (rel or "")).resolve(); t.relative_to(base)
            return t
        except Exception:
            return None

    def fs_list(self, root, rel):
        t = self.fs_resolve(root, rel)
        if t is None or not t.is_dir(): return None
        items = []
        try:
            for e in sorted(t.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))[:300]:
                try: items.append({"name": e.name, "dir": e.is_dir(), "size": 0 if e.is_dir() else e.stat().st_size})
                except OSError: pass
        except OSError:
            return None
        return {"path": rel or "", "items": items}

    def remote_procs(self):
        agg = {}
        for p in psutil.process_iter(["name", "memory_info"]):
            mi = p.info["memory_info"]; n = p.info["name"] or "?"
            if mi: a = agg.setdefault(n, [0, 0]); a[0] += mi.rss; a[1] += 1
        return [{"name": n, "mb": round(v[0] / 1e6), "count": v[1]} for n, v in sorted(agg.items(), key=lambda x: -x[1][0])[:20]]

    def remote_kill(self, name):
        if not self.mem.cfg["allow_power"]: return "Закрытие программ выключено в настройках Новы."
        key = (name or "").lower().replace(".exe", "").strip()
        if not key or key in {"explorer", "winlogon", "csrss", "system", "svchost", "lsass", "services", "dwm", "wininit", "smss", "nova", "python", "pythonw"}:
            return "Этот процесс закрывать нельзя."
        n = 0
        for p in psutil.process_iter(["name"]):
            if (p.info["name"] or "").lower().replace(".exe", "") == key and p.pid != os.getpid():
                try: p.terminate(); n += 1
                except Exception: pass
        return f"Закрыла: {name} ({n})" if n else "Не вижу такой программы."

    def remote_apps(self):
        return sorted(self.apps)[:500]

    def remote_clip_get(self):
        return (self.on_main(self.clip) or "")[:5000]

    # ---------- Telegram: дополнительные возможности ----------
    def tg_id(self, root, rel):
        if len(self.tg_map) > 800: self.tg_map.clear()
        self.tg_seq += 1; self.tg_map[self.tg_seq] = (root, rel)
        return self.tg_seq

    def tg_files(self, chat, root=None, rel=""):
        if not self.is_pro(): self.tg_send(chat, PRO_TEXT); return
        if root is None:
            kb = [[{"text": "📁 " + n, "callback_data": f"f:{self.tg_id(i, '')}"}] for i, (n, _) in enumerate(self.fs_roots())]
            self.tg_send(chat, "Выбери папку:", kb); return
        data = self.fs_list(root, rel)
        if data is None: self.tg_send(chat, "Не получилось открыть папку."); return
        kb = []
        for e in data["items"][:30]:
            r2 = (rel + "/" + e["name"]).strip("/")
            kb.append([{"text": ("📁 " if e["dir"] else "📄 ") + e["name"][:40], "callback_data": f"f:{self.tg_id(root, r2)}"}])
        if rel: kb.append([{"text": "⬆ Назад", "callback_data": f"f:{self.tg_id(root, rel.rpartition('/')[0])}"}])
        kb.append([{"text": "🏠 К списку папок", "callback_data": "s:files"}])
        self.tg_send(chat, f"📂 {self.fs_roots()[int(root)][0]}/{rel}" + (" (показаны первые 30)" if len(data["items"]) > 30 else ""), kb)

    def tg_file_cb(self, chat, fid):
        if not self.is_pro(): self.tg_send(chat, PRO_TEXT); return
        ent = self.tg_map.get(fid)
        if not ent: self.tg_send(chat, "Кнопка устарела, открой /files заново."); return
        t = self.fs_resolve(*ent)
        if t is None: self.tg_send(chat, "Этот путь недоступен."); return
        if t.is_dir(): self.tg_files(chat, ent[0], ent[1]); return
        if not t.is_file(): self.tg_send(chat, "Файл не найден."); return
        if t.stat().st_size > 49 * 1024 * 1024: self.tg_send(chat, "Файл больше 50 МБ, Telegram не пропустит."); return
        self.tg_call("sendChatAction", {"chat_id": chat, "action": "upload_document"})
        with open(t, "rb") as f:
            self.tg_call("sendDocument", {"chat_id": chat}, files={"document": (t.name, f)})

    def tg_procs(self, chat):
        if not self.is_pro(): self.tg_send(chat, PRO_TEXT); return
        kb = [[{"text": f"✖ {p['name']} · {p['mb']} МБ" + (f" ×{p['count']}" if p["count"] > 1 else ""), "callback_data": f"k:{self.tg_id(0, p['name'])}"}]
              for p in self.remote_procs()[:10]]
        self.tg_send(chat, "Что занимает больше всего памяти (нажми, чтобы закрыть):", kb)

    def tg_macros(self, chat):
        names = list(self.mem.d.get("macros", {}))
        if not names: self.tg_send(chat, "Сценариев пока нет. Создай голосом или текстом: «создай сценарий работа: открой дискорд, открой хром»."); return
        self.tg_send(chat, "Какой сценарий запустить?", [[{"text": "▶ " + n, "callback_data": f"m:{self.tg_id(0, n)}"}] for n in names[:20]])

    # ---------- плагины ----------
    def plugin_dir(self, pid): return PLUGINS_DIR / pid

    def plugin_on_map(self): return self.mem.d.setdefault("plugins_on", {})

    def plugin_read(self, pid):
        d = self.plugin_dir(pid)
        manifest_b, code_b = (d / "manifest.json").read_bytes(), (d / "plugin.py").read_bytes()
        mf = json.loads(manifest_b.decode("utf-8"))
        sig = json.loads((d / "signature.json").read_text("utf-8")) if (d / "signature.json").exists() else None
        trust, fp = plugin_trust(manifest_b, code_b, sig)
        return mf, code_b, trust, fp

    def plugin_list(self):
        out = []
        if not PLUGINS_DIR.exists(): return out
        for d in sorted(PLUGINS_DIR.iterdir()):
            if not (d / "manifest.json").exists(): continue
            try: mf, code_b, trust, fp = self.plugin_read(d.name); plugin_check_manifest(mf)
            except Exception as ex:
                log_err("plugin-read", ex); continue
            pid = mf["id"]; en = bool(self.plugin_on_map().get(pid, False))
            locked = trust == "official" and mf.get("requires") == "pro" and not self.is_pro()
            state = "off" if not en else "broken" if trust == "broken" else "locked" if locked else "ok" if pid in self.plugins else "error"
            out.append({"id": pid, "name": mf["name"], "version": mf["version"], "author": mf["author"], "description": mf["description"],
                        "trust": trust, "fp": fp, "requires": mf.get("requires", ""), "permissions": mf.get("permissions", []) if isinstance(mf.get("permissions", []), list) else [],
                        "enabled": en, "state": state, "error": self.plugin_err.get(pid, "")})
        return out

    def plugin_unload(self, pid):
        st = self.plugins.pop(pid, None)
        if st: st["api"]._stop_all()

    def plugin_load(self, pid):
        self.plugin_unload(pid); self.plugin_err.pop(pid, None)
        api = None
        try:
            mf, code_b, trust, fp = self.plugin_read(pid)
            if trust == "broken": raise RuntimeError("файлы плагина изменены после установки: подпись не сходится")
            if vtuple(mf.get("min_nova", "0")) > vtuple(VERSION): raise RuntimeError(f"нужна Нова {mf['min_nova']} или новее")
            if trust == "official" and mf.get("requires") == "pro" and not self.is_pro(): return      # ждёт активный Pro
            api = PluginAPI(self, pid, trust)
            path = str(self.plugin_dir(pid) / "plugin.py")
            ns = {"__name__": "nova_plugin_" + re.sub(r"\W", "_", pid), "__file__": path}
            exec(compile(code_b, path, "exec"), ns)
            if not callable(ns.get("register")): raise RuntimeError("в plugin.py нет функции register(api)")
            ns["register"](api)
            self.plugins[pid] = {"api": api, "name": mf["name"]}
        except Exception as ex:
            self.plugin_err[pid] = str(ex)[:300]; log_err("plugin-load:" + pid, ex)
            if api: api._stop_all()

    def plugin_load_all(self):
        for r in self.plugin_list():
            if r["enabled"] and r["id"] not in self.plugins and r["state"] != "broken": self.plugin_load(r["id"])

    def plugin_install(self, path):
        """Ставит плагин из файла (или из байтов). Ничего не спрашивает: окна показывает plugin_install_ui."""
        data = bytes(path) if isinstance(path, (bytes, bytearray)) else Path(path).read_bytes()
        info = plugin_inspect(data); mf, trust = info["mf"], info["trust"]
        if trust == "broken": raise ValueError("подпись не сходится: файл изменён или подделан")
        pid = mf["id"]
        if pid.startswith("nova.") and trust != "official": raise ValueError("код «nova.…» зарезервирован за официальными плагинами")
        d = self.plugin_dir(pid)
        if (d / "manifest.json").exists():
            try: old = self.plugin_read(pid); old_ver, old_trust, old_fp = old[0]["version"], old[2], old[3]
            except Exception: old_ver, old_trust, old_fp = "0", "unsigned", ""
            if old_trust == "official" and trust != "official": raise ValueError("этот плагин уже установлен как официальный, сторонний файл его не заменит")
            if old_trust == "signed" and (trust != "signed" or info["fp"] != old_fp): raise ValueError("плагин уже установлен с другой подписью, сначала удали его")
            if vtuple(mf["version"]) < vtuple(old_ver): raise ValueError(f"уже установлена более новая версия ({old_ver})")
        self.plugin_unload(pid)
        d.mkdir(parents=True, exist_ok=True)
        (d / "manifest.json").write_bytes(info["manifest_b"]); (d / "plugin.py").write_bytes(info["code_b"])
        if info["sig"]: (d / "signature.json").write_text(json.dumps(info["sig"]), "utf-8")
        else: (d / "signature.json").unlink(missing_ok=True)
        if trust == "official": self.plugin_on_map()[pid] = True
        else: self.plugin_on_map().setdefault(pid, False)
        self.mem.save()
        if self.plugin_on_map().get(pid): self.plugin_load(pid)
        return {"id": pid, "name": mf["name"], "version": mf["version"], "trust": trust, "fp": info["fp"], "author": mf["author"],
                "requires": mf.get("requires", ""), "enabled": bool(self.plugin_on_map().get(pid))}

    def plugin_remove(self, pid):
        self.plugin_unload(pid)
        shutil.rmtree(self.plugin_dir(pid), ignore_errors=True)
        self.plugin_on_map().pop(pid, None); self.plugin_err.pop(pid, None); self.mem.save()

    def plugin_toggle(self, pid, on):
        if on:
            try: mf, _, trust, fp = self.plugin_read(pid)
            except Exception: return
            if trust == "broken": self.flash("Файлы плагина изменены, включить его нельзя", 4000); return
            if trust != "official":
                who = f"подписан ключом {fp}" if trust == "signed" else "БЕЗ ПОДПИСИ"
                txt = (f"Включить сторонний плагин «{mf['name']}»?\nАвтор (по словам разработчика): {mf['author']}\nПодпись: {who}\n\n"
                       "Плагин выполняется внутри Новы с твоими правами: он может читать файлы, ходить в сеть и управлять компьютером. "
                       "Включай, только если доверяешь автору.")
                if QMessageBox.question(self, tr("Подтверждение"), tr(txt)) != QMessageBox.StandardButton.Yes: return
        self.plugin_on_map()[pid] = bool(on); self.mem.save()
        if on: self.plugin_load(pid)
        else: self.plugin_unload(pid)

    def plugin_pick(self):
        ps, _ = QFileDialog.getOpenFileNames(self, tr("Выбрать плагин"), "", "Плагины Новы (*.novaplugin)")
        if ps: self.plugin_install_ui(ps)

    def plugin_install_ui(self, paths):
        for p in paths:
            try: r = self.plugin_install(p)
            except Exception as ex:
                QMessageBox.warning(self, tr("Плагин"), f"{Path(str(p)).name}: {ex}"); continue
            badge = {"official": "✅ Официальный плагин", "signed": f"⚠ Сторонний плагин, подписан ключом {r['fp']}", "unsigned": "⛔ Плагин без подписи"}[r["trust"]]
            if r["trust"] != "official": extra = "\n\nПлагин установлен, но ВЫКЛЮЧЕН. Включай его переключателем, только если доверяешь автору."
            elif r["requires"] == "pro" and not self.is_pro(): extra = "\n\nЭтому плагину нужен активный Pro: введи ключ в настройках, и он заработает."
            else: extra = ""
            QMessageBox.information(self, tr("Плагин установлен"), tr(f"«{r['name']}» {r['version']}\nАвтор: {r['author']}\n{badge}{extra}"))

    def plugin_row(self, r, refill):
        f = QFrame(); f.setStyleSheet(f"QFrame{{background:{PANEL};border-radius:14px;}}")
        v = QVBoxLayout(f); v.setContentsMargins(14, 10, 14, 10); v.setSpacing(4)
        top = QHBoxLayout()
        title = QLabel(f"<b>{htmllib.escape(r['name'])}</b> <span style='color:{MUTE}'>v{htmllib.escape(r['version'])}</span>"); top.addWidget(title, 1)
        sw = Toggle(CYAN); sw.setChecked(r["enabled"])
        sw.toggled.connect(lambda on, pid=r["id"]: (self.plugin_toggle(pid, on), refill())); top.addWidget(sw)
        v.addLayout(top)
        col_, txt_ = {"official": (CYAN, "✅ Официальный плагин"), "signed": ("#ffb454", f"⚠ Сторонний, подписан ключом {r['fp']}"),
                      "unsigned": (PINK, "⛔ Без подписи"), "broken": (PINK, "⛔ Подпись не сходится")}[r["trust"]]
        v.addWidget(QLabel(f"<span style='color:{col_}'>{htmllib.escape(tr(txt_))}</span>"))
        who = tr("проверен автором Новы") if r["trust"] == "official" else tr("заявлено разработчиком, не проверено")
        a = QLabel(htmllib.escape(f"{tr('Автор')}: {r['author']} ({who})")); a.setStyleSheet(f"color:{MUTE};"); v.addWidget(a)
        d = QLabel(htmllib.escape(r["description"])); d.setWordWrap(True); v.addWidget(d)
        if r["permissions"]:
            pm = QLabel(htmllib.escape(tr("Заявленные права") + ": " + ", ".join(str(x) for x in r["permissions"][:8]))); pm.setStyleSheet(f"color:{MUTE};font-size:11px;"); v.addWidget(pm)
        status = {"locked": "🔒 Нужен Pro: введи ключ ниже", "error": "Ошибка: " + r["error"], "ok": "Работает", "off": "Выключен", "broken": "Файлы изменены, плагин отключён"}.get(r["state"], "")
        s = QLabel(htmllib.escape(tr(status))); s.setWordWrap(True); s.setStyleSheet(f"color:{MUTE};"); v.addWidget(s)
        rm = QPushButton(tr("Удалить")); rm.setObjectName("chip")
        rm.clicked.connect(lambda _=False, pid=r["id"]: (self.plugin_remove(pid), refill())); v.addWidget(rm, 0, Qt.AlignmentFlag.AlignRight)
        return f

    def plugin_route(self, t, raw):
        """Команды плагинов проверяются раньше встроенных. Функция плагина может вернуть None («это не моё»)."""
        for pid, st in list(self.plugins.items()):
            for rx, fn in st["api"]._cmds:
                m = rx.search(t)
                if not m: continue
                try: res = fn(m, raw)
                except Exception as ex:
                    log_err("plugin-cmd:" + pid, ex); return f"Плагин «{st['name']}» сломался: {str(ex)[:150]}"
                if res is not None: return res
        return None

    def plugin_buttons(self):
        return [{"plugin": st["name"], "label": b["label"], "text": b["text"]} for st in self.plugins.values() for b in st["api"]._buttons]

    def tg_plugins(self, chat):
        bs = self.plugin_buttons()
        if not bs: self.tg_send(chat, "Плагины не установлены или не добавили кнопок."); return
        self.tg_send(chat, "Плагины:", [[{"text": b["label"], "callback_data": f"p:{self.tg_id(0, b['text'])}"}] for b in bs[:20]])

    # ---------- потокобезопасный UI ----------
    def ui(self, fn, *a): self.bridge.call.emit(lambda: fn(*a))

    def after(self, ms, fn): QTimer.singleShot(ms, fn)

    def on_main(self, fn, timeout=3):
        """Выполнить fn в потоке интерфейса и вернуть результат (для голосовых команд)."""
        if threading.current_thread() is threading.main_thread():
            try: return fn()
            except Exception: return None
        box, ev = [], threading.Event()

        def run():
            try: box.append(fn())
            except Exception: box.append(None)
            ev.set()
        self.ui(run); ev.wait(timeout)
        return box[0] if box else None

    def take(self):
        with self._bl:
            if self.busy: return False
            self.busy = True; return True

    def is_busy(self):
        with self._bl: return self.busy

    def release(self):
        with self._bl: self.busy = False

    def toggle_row(self, text, color, checked, slot):
        t = Toggle(color); t.setChecked(bool(checked)); t.toggled.connect(slot)
        box = QWidget(); h = QHBoxLayout(box); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(10)
        lb = QLabel(text); lb.setStyleSheet(f"color:{MUTE};")
        h.addStretch(); h.addWidget(t); h.addWidget(lb); h.addStretch()
        return box, t, lb

    def show_front(self):
        self.showNormal(); self.raise_(); self.activateWindow()

    def on_escape(self):
        if self.fbar.isVisible() and self.fent.hasFocus(): self.close_find()
        else: self.do_skip()

    def orb_click(self):
        if self.state_ in ("speaking", "listening"): self.do_skip()
        else: self.start_voice()

    def showEvent(self, e):
        super().showEvent(e); dark_titlebar(self)

    def closeEvent(self, e):
        if self.mem.cfg["tray_close"] and self.tray and not self.really_quit:
            e.ignore(); self.hide(); self.tray.showMessage(self.mem.cfg["name"], "Я в трее — слушаю дальше.", QSystemTrayIcon.MessageIcon.NoIcon, 2500); return
        e.accept(); self.quit_app()

    def quit_app(self):
        self.really_quit = True; self.autosave()
        for x in list(self.timers):
            try: x["tm"].cancel()
            except Exception: pass
        try: self.remote_stop()
        except Exception: pass
        self.tg_gen += 1
        for _pid in list(getattr(self, "plugins", {})): self.plugin_unload(_pid)
        tid = getattr(self, "_hk_tid", None)
        if tid and os.name == "nt":
            try: ctypes.windll.user32.PostThreadMessageW(tid, 0x0012, 0, 0)      # WM_QUIT: цикл горячей клавиши завершится и снимет её
            except Exception: pass
        try: pygame.mixer.quit()
        except Exception: pass
        threading.Timer(2.0, lambda: os._exit(0)).start(); QApplication.quit()

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls(): e.acceptProposedAction()

    def dropEvent(self, e):
        fs = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile() and os.path.isfile(u.toLocalFile())]
        pl = [f for f in fs if f.lower().endswith(".novaplugin")]
        if pl: self.plugin_install_ui(pl)
        fs = [f for f in fs if f not in pl]
        if fs: self.add_att(fs)

    # ---------- оформление ----------
    def mkfmt(self, fg=None, bg=None, size=0, bold=False, family=None, underline=False):
        f = QTextCharFormat()
        if fg: f.setForeground(QColor(fg))
        if bg: f.setBackground(QColor(bg))
        if family: f.setFontFamilies([family])
        if size: f.setFontPointSize(size)
        if bold: f.setFontWeight(QFont.Weight.Bold)
        if underline: f.setFontUnderline(True)
        return f

    def setup_tags(self, fs):
        m = self.mkfmt; self.fs = fs
        self.tagfmt = {"who_me": m("#a995ff", size=fs - 1, bold=True), "who_ai": m(CYAN, size=fs - 1, bold=True),
                       "time": m(MUTE, size=fs - 3), "me": m(), "ai": m(), "b": m("#ffffff", bold=True),
                       "code": m("#ffb3c4", CARD, fs - 1, family="Consolas"), "cb": m("#d6dcff", CARD, fs - 1, family="Consolas"),
                       "h": m(CYAN, size=fs + 1, bold=True), "bl": m(), "cbh": m(MUTE, CARD, fs - 2, family="Consolas"),
                       "link": m("#7cd4ff", underline=True), "copy": m("#ffffff", VIO, fs - 2, bold=True)}
        self.tx.setFont(QFont("Segoe UI", fs))

    def fmt(self, tags, href=None):
        f = QTextCharFormat(); f.setForeground(QColor(TEXT)); f.setFontFamilies(["Segoe UI"]); f.setFontPointSize(self.fs)
        for t in tags:
            if t in self.tagfmt: f.merge(self.tagfmt[t])
        if href: f.setAnchor(True); f.setAnchorHref(href)
        return f

    def apply_ui(self):
        c = self.mem.cfg
        self.theme = THEMES.get(c["theme"], THEMES["Аврора"])
        self.setWindowOpacity(max(0.4, min(1.0, c["opacity"] / 100)))
        if self._topmost != bool(c["topmost"]):
            first = self._topmost is None; self._topmost = bool(c["topmost"])
            if not first or self._topmost:
                vis = self.isVisible(); self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, self._topmost)
                if vis: self.show()
        if int(c["font_size"]) != self.fs: self.setup_tags(int(c["font_size"]))

    def cfg_set(self, key, val):
        self.mem.cfg[key] = val; self.mem.save()
        if key in UI_KEYS: self.ui(self.apply_ui)
        if key == "autostart": set_autostart(bool(val))

    def set_state(self, s):
        self.state_ = s
        txt = {"idle": "Нажми на шар и говори или пиши внизу", "listening": "Слушаю… (Esc — отмена)", "thinking": "Думаю…",
               "waiting": f"Жду обращения: скажи «{self.mem.cfg['name']}…»  (или пиши внизу)",
               "speaking": "Говорю… (Esc — пропустить)"}[s]
        self.ui(lambda: self.status.setText(tr(txt)))

    # ---------- вывод в чат ----------
    def scroll_end(self):
        sb = self.tx.verticalScrollBar(); sb.setValue(sb.maximum())

    def put(self, text, *tags, href=None):
        sb = self.tx.verticalScrollBar(); stick = sb.value() >= sb.maximum() - 8
        cur = QTextCursor(self.tx.document()); cur.movePosition(QTextCursor.MoveOperation.End)
        cur.insertText(text if "me" in tags else tr(text), self.fmt(tags, href))          # отдельный курсор: выделение пользователя не сбивается
        if stick: QTimer.singleShot(0, self.scroll_end)

    def head(self, who):
        k = "me" if who == "Ты" else "ai"
        cur = QTextCursor(self.tx.document()); cur.movePosition(QTextCursor.MoveOperation.End)
        bf = QTextBlockFormat(); bf.setAlignment(Qt.AlignmentFlag.AlignRight if k == "me" else Qt.AlignmentFlag.AlignLeft)
        cur.setBlockFormat(bf)
        self.put(who + "  ", "who_" + k); self.put(time.strftime("%H:%M") + "\n", "time")

    def user_msg(self, text, att=None):
        self.head("Ты"); self.put(text + "\n", "me")
        if att and (att["img"] or att["file"]): self.show_att(att)
        else: self.put("\n")

    def md(self, text):
        code = None
        for line in text.strip().split("\n"):
            if line.strip().startswith("```"):
                if code is None: code = [line.strip()[3:].strip()]
                else: self.code_block(code); code = None
                continue
            if code is not None: code.append(line); continue
            if m := re.match(r"^#{1,3}\s+(.*)", line): self.put(m[1] + "\n", "h"); continue
            m = re.match(r"^\s*([-*•]|\d+[.)])\s+(.*)", line)
            pre = "bl" if m else None
            body = (("• " if m[1] in "-*•" else m[1] + " ") + m[2]) if m else line
            for part in re.split(r"(\*\*.+?\*\*|`.+?`)", body):
                if len(part) > 4 and part.startswith("**") and part.endswith("**"): self.put(part[2:-2], "b", pre)
                elif len(part) > 2 and part.startswith("`") and part.endswith("`"):
                    s = part[1:-1]
                    if re.fullmatch(r"[A-Za-z]:[\\/].+", s): self.put(s, "link", "code", pre, href=s); self.last_path = s
                    else: self.put(s, "code", pre)
                else: self.put_rich(part, pre)
            self.put("\n", pre)
        if code is not None: self.code_block(code)
        self.put("\n")

    def code_block(self, code):
        lang, lines = code[0], code[1:]
        body = "\n".join(lines).rstrip("\n")
        self.nblk += 1; tag = f"blk{self.nblk}"; self.blocks[tag] = body; self.last_code = body
        self.put((lang or "код") + "  ", "cbh"); self.put(" ⧉ Копировать ", "copy", href="copy:" + tag); self.put("\n", "cbh")
        for ln in lines: self.put(ln + "\n", "cb")
        self.put("\n")

    def put_rich(self, text, *tags):
        pos = 0
        for m in PATH_RE.finditer(text):
            p = m[0].rstrip(".,;:)»")
            if m.start() > pos: self.put(text[pos:m.start()], *tags)
            self.put(p, "link", *tags, href=p); self.last_path = p; pos = m.start() + len(p)
        if pos < len(text): self.put(text[pos:], *tags)

    def anchor_click(self, url):
        h = url.toString()
        if h.startswith("copy:"):
            self.copy_text(self.blocks.get(h[5:], "")); self.flash("Код скопирован", 1500)
        elif not self.open_path(h): self.flash("Файл не найден")

    # ---------- выделение, копирование, поиск ----------
    def copy_text(self, s):
        if s: QApplication.clipboard().setText(s)

    def sel_text(self):
        return self.tx.textCursor().selectedText().replace("\u2029", "\n").replace("\ufffc", "")

    def copy_sel(self): self.copy_text(self.sel_text())

    def clip(self): return QApplication.clipboard().text()

    def ctx_menu(self, pos):
        m = QMenu(self); has = bool(self.sel_text())
        href = self.tx.anchorAt(pos)
        if href and not href.startswith("copy:"):
            m.addAction("Открыть файл / папку", lambda: self.open_path(href))
            m.addAction("Показать в папке", lambda: self.open_path(href, True))
            m.addAction("Копировать путь", lambda: self.copy_text(href)); m.addSeparator()
        m.addAction("Копировать выделенное   Ctrl+C", self.copy_sel).setEnabled(has)
        m.addAction("Копировать последний ответ", lambda: self.copy_text(DETAILS_RE.sub("\n", self.last_ai)))
        m.addAction("Выделить всё   Ctrl+A", self.tx.selectAll); m.addSeparator()
        m.addAction("Озвучить выделенное", lambda: self.speak_async(self.sel_text())).setEnabled(has)
        m.addAction("Поиск по чату   Ctrl+F", self.open_find)
        m.addAction("Сохранить чат…", self.save_chat)
        m.addAction("Очистить чат   Ctrl+L", self.clear_chat)
        for _a in m.actions(): _a.setText(tr(_a.text()))
        m.exec(self.tx.mapToGlobal(pos))

    def speak_async(self, text):
        if text.strip() and not self.is_busy(): threading.Thread(target=self._speak_bg, args=(text.strip()[:1500],), daemon=True).start()

    def _speak_bg(self, text):
        if not self.take(): return
        try: self.say(text)
        finally: self.release(); self.set_state("idle")

    def open_find(self):
        self.fbar.show(); s = self.sel_text().strip()
        if s and "\n" not in s: self.fent.setText(s)
        self.fent.setFocus(); self.fent.selectAll(); self.find_update()

    def close_find(self):
        self.tx.setExtraSelections([]); self.fbar.hide(); self.tx.setFocus()

    def find_update(self, *_):
        q, sels = self.fent.text(), []
        if q:
            doc = self.tx.document(); cur = QTextCursor(doc)
            while True:
                cur = doc.find(q, cur)
                if cur.isNull(): break
                s = QTextEdit.ExtraSelection(); f = QTextCharFormat(); f.setBackground(QColor("#5a4a1a"))
                s.cursor, s.format = cur, f; sels.append(s)
        self.tx.setExtraSelections(sels)
        if q: self.tx.moveCursor(QTextCursor.MoveOperation.Start); self.find_next()

    def find_next(self):
        q = self.fent.text()
        if q and not self.tx.find(q):
            self.tx.moveCursor(QTextCursor.MoveOperation.Start); self.tx.find(q)

    def save_chat(self):
        p, _ = QFileDialog.getSaveFileName(self, "Сохранить чат", "nova_chat_" + time.strftime("%Y%m%d_%H%M") + ".txt",
                                           "Текст (*.txt);;Markdown (*.md)")
        if p:
            try: Path(p).write_text(self.chat_text(), "utf-8")
            except Exception as ex: self.put(f"Не удалось сохранить: {ex}\n", "time")

    def clear_chat(self): self.tx.clear(); self.blocks.clear()

    # ---------- таймеры, погода, скриншот и прочие умения ----------
    @staticmethod
    def beep():
        try:
            import winsound
            for f in (880, 1175, 1568): winsound.Beep(f, 180)
        except Exception: pass

    @staticmethod
    def press_key(vk, n=1):
        for _ in range(n):
            ctypes.windll.user32.keybd_event(vk, 0, 0, 0); ctypes.windll.user32.keybd_event(vk, 0, 2, 0)

    def notify(self, text):
        for _ in range(300):
            if self.take(): break
            time.sleep(0.2)
        else: return
        try: self.say(text)
        finally: self.release(); self.set_state("idle")

    def fire(self, end):
        item = next((x for x in self.timers if x["end"] == end), None)
        if not item: return
        self.timers.remove(item); self.beep()
        msg = f"Напоминаю: {item['what']}." if item["what"] else "Таймер сработал!"
        self.tg_notify("⏰ " + msg)
        self.notify(msg)

    def weather(self, city):
        cands = [city]
        if len(city) > 3 and city[-1] in "еуыи": cands += [city[:-1] + x for x in ("а", "я", "ь", "")]    # «в Москве» → «Москва»
        for q in dict.fromkeys(cands):
            try:
                r = requests.get("https://wttr.in/" + quote(q), params={"format": "%l|%C|%t|%f|%w|%h", "lang": UI_LANG, "m": "1"},
                                 headers={"User-Agent": "curl/8.0"}, timeout=7)
            except requests.RequestException: return "Не получилось узнать погоду — проверь интернет."
            parts = [x.strip() for x in r.text.split("|")]
            if r.ok and len(parts) == 6 and "Unknown" not in r.text: break
        else: return f"Не нашла город «{city}»."
        place, cond, temp, feels, wind, hum = parts
        wind = re.sub(r"[←-⇿]", "", wind).replace("km/h", " километров в час").replace("m/s", " метров в секунду").strip()
        return (f"{place}: {cond}, {temp}, ощущается как {feels}.", f"- **Ветер:** {wind}\n- **Влажность:** {hum}")

    def capture(self, hide=True):
        """Снимок всех мониторов → (путь, None) или (None, текст ошибки)."""
        try: from PIL import ImageGrab
        except ImportError: return None, "Для скриншотов нужна библиотека Pillow: pip install pillow."
        d = known_dir("Pictures") / "Nova"; d.mkdir(parents=True, exist_ok=True)
        p = d / time.strftime("screen_%Y%m%d_%H%M%S.png")
        if hide: self.ui(self.showMinimized); time.sleep(0.7)               # прячем окно, чтобы оно не попало в кадр
        try: ImageGrab.grab(all_screens=True).save(p)
        except Exception as ex: return None, f"Не получилось сделать скриншот: {ex}"
        finally:
            if hide: self.ui(self.showNormal)
        self.last_shot = self.last_path = str(p)
        return p, None

    def ps(self, script, timeout=20):
        try: subprocess.run(["powershell", "-NoProfile", "-STA", "-Command", script], creationflags=0x08000000, timeout=timeout, check=True); return True
        except Exception: return False

    def clip_image(self, p):      # картинка в буфер обмена: вставляется в Paint, мессенджеры, документы
        q = str(p).replace("'", "''")
        return os.name == "nt" and self.ps("Add-Type -AssemblyName System.Windows.Forms,System.Drawing; "
                                           f"$i=[System.Drawing.Image]::FromFile('{q}'); [System.Windows.Forms.Clipboard]::SetImage($i); $i.Dispose()")

    def clip_file(self, p):       # сам файл в буфер обмена: вставляется в Проводник, Telegram, Discord как вложение
        return os.name == "nt" and self.ps("Set-Clipboard -Path '" + str(p).replace("'", "''") + "'")

    def screenshot(self):
        p, err = self.capture()
        if err: return err
        tip = "Он уже в буфере обмена — вставляй через Ctrl+V." if self.clip_image(p) else "Он сохранён в файл."
        return (f"Скриншот сделан. {tip}", f"`{p}`\n\nКлик по пути открывает файл, правая кнопка — показать в папке.")

    def look(self, question=""):
        """Зрение: снимаем экран и отдаём картинку ИИ."""
        if not self.mem.cfg["vision"]: return "Зрение выключено в настройках."
        if not self.mem.cfg["ai"]: return "ИИ отключён в настройках."
        p, err = self.capture()
        if err: return err
        q = question.strip() or "Опиши, что сейчас на экране и чем я занят. Коротко и по делу."
        titles = ""
        if os.name == "nt":
            try:
                here, other = list_windows()
                titles = "\n\nОткрытые окна на этом рабочем столе: " + "; ".join(x[:70] for x in here[:20]) + (
                    "\nНа других столах: " + "; ".join(x[:70] for x in other[:15]) if other else "")
            except Exception: pass
        res = self.ask_ai(q + "\n\n(К сообщению приложен реальный снимок моего экрана — смотри на него и отвечай по нему. "
                          "Не говори, что не можешь видеть экран.)" + titles, learn=False, att={"img": [str(p)], "file": []})
        if res and titles and not getattr(self, "ai_ok", True):       # ИИ не ответил: хотя бы покажем список окон
            return (res, titles.strip().replace("; ", "\n- ").replace("Открытые окна на этом рабочем столе: ", "**На этом столе:**\n- "))
        return res

    # ---------- ссылки на файлы ----------
    def open_path(self, p, reveal=False):
        p = os.path.normpath(os.path.expandvars(os.path.expanduser(str(p).strip().strip('"`'))))
        if not os.path.exists(p): return False
        self.last_path = p
        try:
            if os.name == "nt":
                if reveal: subprocess.Popen(["explorer", "/select," + p])
                else: os.startfile(p)
            else: subprocess.Popen(["xdg-open", os.path.dirname(p) if reveal else p])
        except Exception: return False
        return True

    def flash(self, msg, ms=2500):
        def go():
            self.status.setText(tr(msg)); QTimer.singleShot(ms, lambda: self.set_state(self.state_))
        self.ui(go)

    # ---------- вложения: до 10 фото и до 10 файлов ----------
    def pick_files(self):
        ps, _ = QFileDialog.getOpenFileNames(self, f"Прикрепить фото и файлы (до {MAX_ATT} фото и {MAX_ATT} файлов)")
        if ps: self.add_att(ps)

    def add_att(self, paths):
        over = 0
        for p in paths:
            p = str(p); k = "img" if Path(p).suffix.lower() in IMG_EXT else "file"
            if p in self.att[k]: continue
            if len(self.att[k]) >= MAX_ATT: over += 1; continue
            self.att[k].append(p)
        self.refresh_att()
        if over: self.flash(f"Максимум {MAX_ATT} фото и {MAX_ATT} файлов — лишнее пропущено")

    def remove_att(self, k, p):
        if p in self.att[k]: self.att[k].remove(p)
        self.refresh_att()

    def clear_att(self): self.att = {"img": [], "file": []}; self.refresh_att()

    def refresh_att(self):
        lay = self.abar.layout()
        while lay.count():
            w = lay.takeAt(0).widget()
            if w: w.deleteLater()
        n_i, n_f = len(self.att["img"]), len(self.att["file"])
        if not (n_i or n_f): self.abar.hide(); return
        inner = QWidget(); g = QGridLayout(inner); g.setContentsMargins(0, 0, 0, 0); g.setSpacing(6)
        lb = QLabel(f"Фото {n_i}/{MAX_ATT} · Файлы {n_f}/{MAX_ATT}"); lb.setStyleSheet(f"color:{MUTE};font-size:12px;"); g.addWidget(lb, 0, 0, 1, 2)
        clr = QPushButton("Убрать все"); clr.setObjectName("chip"); clr.clicked.connect(self.clear_att); g.addWidget(clr, 0, 2)
        items = [("img", p) for p in self.att["img"]] + [("file", p) for p in self.att["file"]]
        for i, (k, p) in enumerate(items):
            nm = Path(p).name; nm = nm if len(nm) <= 16 else nm[:13] + "…"
            b = QPushButton(("🖼 " if k == "img" else "📄 ") + nm + " ✕"); b.setObjectName("chip")
            b.clicked.connect(lambda _=False, k=k, p=p: self.remove_att(k, p)); g.addWidget(b, 1 + i // 3, i % 3)
        lay.addWidget(inner); self.abar.show()

    def paste_media(self):
        """Ctrl+V в строке ввода: картинка или файлы из Проводника → вложения; обычный текст вставляется как всегда."""
        cb = QApplication.clipboard(); md = cb.mimeData()
        if md.hasUrls():
            fs = [u.toLocalFile() for u in md.urls() if u.isLocalFile() and os.path.isfile(u.toLocalFile())]
            if fs: self.add_att(fs); return True
        if md.hasImage() and not md.text().strip():
            im = cb.image()
            if not im.isNull():
                d = HOME / "attach"; d.mkdir(parents=True, exist_ok=True)
                p = d / time.strftime("paste_%Y%m%d_%H%M%S.png"); im.save(str(p)); self.add_att([p]); return True
        return False

    def put_thumb(self, p):
        im = QImage(str(p))
        if im.isNull(): self.put("🖼 " + Path(p).name, "time"); return
        im = im.scaled(150, 150, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        cur = QTextCursor(self.tx.document()); cur.movePosition(QTextCursor.MoveOperation.End); cur.insertImage(im); cur.insertText(" ")

    def show_att(self, att):
        for p in att["img"]: self.put_thumb(p)
        for p in att["file"]: self.put(("  " if att["img"] else "") + "📄 " + Path(p).name, "time")
        self.put("\n")

    # ---------- автосохранение чата ----------
    def chat_text(self): return self.tx.toPlainText().replace("\ufffc", "").strip()

    def chat_files(self, d):
        return sorted((f for f in Path(d).glob("chat_*.*") if f.suffix in (".txt", ".md")), key=lambda f: f.stat().st_mtime, reverse=True)

    def autosave(self):
        c = self.mem.cfg
        if not c["autosave"]: return
        txt = self.chat_text()
        if not txt or txt == self.saved_txt: return
        try:
            d = Path(c["autosave_dir"]); d.mkdir(parents=True, exist_ok=True)
            ext = c["autosave_fmt"] if c["autosave_fmt"] in ("txt", "md") else "txt"
            p = d / f"{self.stem}.{ext}"
            body = (f"# Чат с {c['name']} — {time.strftime('%d.%m.%Y %H:%M')}\n\n" if ext == "md" else "") + txt + "\n"
            tmp = p.with_suffix(".tmp"); tmp.write_text(body, "utf-8"); os.replace(tmp, p)
            self.saved_txt = txt
            if int(c["autosave_keep"]) > 0:
                for f in self.chat_files(d)[int(c["autosave_keep"]):]: f.unlink(missing_ok=True)
        except Exception: pass

    def autosave_tick(self):
        self.autosave(); QTimer.singleShot(max(5, int(self.mem.cfg["autosave_sec"])) * 1000, self.autosave_tick)

    def restore_last(self):
        try:
            fs = self.chat_files(self.mem.cfg["autosave_dir"])
            if fs:
                self.put("— прошлый сеанс —\n", "time"); self.put(fs[0].read_text("utf-8")[-6000:].strip() + "\n", "time")
                self.put("— новый сеанс —\n\n", "time")
        except Exception: pass

    def toggle_wake(self, on=None):
        on = bool(self.wake_t.isChecked() if on is None else on); self.cfg_set("wake", on); self.conv_until = 0
        if not on: self.stop_rec.set()
        if self.state_ in ("idle", "waiting"): self.set_state("waiting" if on else "idle")

    # ---------- самообновление из GitHub ----------
    def check_update(self):
        """→ (info | None, текст ошибки). Источник: GitHub Releases; если релизов ещё нет — файл nova.py из ветки main."""
        try:
            r = requests.get(f"{API}/releases/latest", headers=UA, timeout=10)
            if r.status_code == 200:
                j = r.json(); tag = j["tag_name"]; ver = tag.lstrip("vV")
                if vtuple(ver) <= vtuple(VERSION): return None, ""
                assets = {a["name"].lower(): a["browser_download_url"] for a in j.get("assets", [])}
                if FROZEN:
                    if "nova.exe" not in assets: return None, "В релизе нет файла Nova.exe."
                    return dict(version=ver, kind="exe", url=assets["nova.exe"], sha=assets.get("nova.exe.sha256"), notes=j.get("body") or ""), ""
                return dict(version=ver, kind="py", url=assets.get("nova.py", f"{RAW}/{tag}/nova.py"), notes=j.get("body") or ""), ""
            if r.status_code == 404 and not FROZEN:
                src = requests.get(f"{RAW}/main/nova.py", headers=UA, timeout=15); src.raise_for_status()
                m = re.search(r'^VERSION\s*=\s*"([^"]+)"', src.text, re.M)
                if m and vtuple(m[1]) > vtuple(VERSION): return dict(version=m[1], kind="py", url=f"{RAW}/main/nova.py", notes=""), ""
                return None, ""
            if r.status_code == 403: return None, "GitHub временно ограничил запросы — попробую позже."
            return None, f"GitHub ответил кодом {r.status_code}."
        except requests.RequestException: return None, "Нет связи с GitHub."

    def install_update(self, info):
        """Скачивает и подменяет себя. None — всё хорошо (после этого нужно закрыться), иначе текст ошибки."""
        tmp = HOME / "update"; tmp.mkdir(parents=True, exist_ok=True)
        part = tmp / ("Nova_new.exe" if info["kind"] == "exe" else "nova_new.py"); h = hashlib.sha256()
        try:
            r = requests.get(info["url"], headers={"User-Agent": UA["User-Agent"]}, timeout=(10, 120), stream=True); r.raise_for_status()
            with open(part, "wb") as f:
                for ch in r.iter_content(1 << 16): f.write(ch); h.update(ch)
        except Exception as ex: return f"Не удалось скачать обновление: {ex}"
        if info["kind"] == "py":
            try:
                src = part.read_text("utf-8"); compile(src, "nova.py", "exec")                  # файл должен хотя бы компилироваться
                m = re.search(r'^VERSION\s*=\s*"([^"]+)"', src, re.M)
                if not m or vtuple(m[1]) <= vtuple(VERSION): return "Скачанный файл не новее текущего — не ставлю."
                shutil.copy2(SELF, str(SELF) + ".bak"); os.replace(part, SELF)
            except Exception as ex: return f"Не получилось поставить обновление: {ex}"
            subprocess.Popen([sys.executable, str(SELF), "--restarted"], cwd=str(SELF.parent))
            return None
        if part.stat().st_size < 5_000_000: return "Скачанный файл слишком маленький — отменяю."
        if info.get("sha"):
            try: want = requests.get(info["sha"], headers={"User-Agent": UA["User-Agent"]}, timeout=10).text.split()[0].lower()
            except Exception: return "Не получилось проверить контрольную сумму — отменяю."
            if want != h.hexdigest(): part.unlink(missing_ok=True); return "Контрольная сумма не совпала — обновление отменено."
        # exe нельзя перезаписать, пока он запущен, зато можно ПЕРЕИМЕНОВАТЬ: старый уходит в *.old, новый встаёт на его место.
        # Никаких bat-файлов и окон cmd.
        old = SELF.with_name(f"{SELF.name}.{int(time.time())}.old")
        try: os.replace(SELF, old)
        except Exception as ex:
            log_err("update-rename", ex)
            return "Не получилось заменить файл. Перенеси Nova.exe в обычную папку (например, на рабочий стол) и попробуй снова."
        try: shutil.copy2(part, SELF)
        except Exception as ex:
            log_err("update-copy", ex)
            try: os.replace(old, SELF)
            except Exception: pass
            return f"Не получилось записать новую версию: {ex}"
        part.unlink(missing_ok=True)
        env = {k: v for k, v in os.environ.items() if not k.startswith(("_MEI", "_PYI"))}
        env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"          # новый exe распаковывается в свою временную папку
        try:
            subprocess.Popen([str(SELF), "--restarted"], env=env, cwd=str(SELF.parent), close_fds=True, creationflags=0x00000208,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as ex:
            log_err("update-start", ex)
            return "Обновление установлено, но запустить новую версию не вышло. Закрой Нову и открой Nova.exe вручную."
        return None

    def update_flow(self, silent=False):
        """Проверка → подтверждение → установка → перезапуск. Возвращает текст для пользователя ('' — уже всё сказано)."""
        if not self.upd_lock.acquire(blocking=False): return "Обновление уже идёт."
        try:
            info = self.pending
            if not info:
                info, err = self.check_update()
                if err: return err
                if not info: return f"У тебя последняя версия — {VERSION}."
                self.pending = info
            if not silent and not self.confirm(f"Обновить Нову {VERSION} → {info['version']}?\nПриложение перезапустится.", force=True):
                return "Хорошо, не обновляю."
            self.flash("Скачиваю обновление…", 60000)
            self.save_whatsnew(info)
            err = self.install_update(info)
            if err: return err
            self.ui(self.quit_app); return ""
        finally: self.upd_lock.release()

    def btn_update(self):
        def run():
            r = self.update_flow()
            if r: self.ui(self.put, r + "\n\n", "time")
        threading.Thread(target=run, daemon=True).start()

    def show_update(self, info):
        self.upd_btn.setText(tr(f"⬆ Обновить до {info['version']}")); self.upd_btn.show()
        self.put(f"Доступно обновление {VERSION} → {info['version']}. Нажми «⬆ Обновить» вверху или скажи «обнови себя».\n\n", "time")

    def update_loop(self):
        time.sleep(8)
        while True:
            c = self.mem.cfg
            try:
                if c["auto_update"]:
                    info, _ = self.check_update()
                    if info and (not self.pending or self.pending["version"] != info["version"]):
                        self.pending = info; self.ui(self.show_update, info)
                        if c["auto_install"]: self.update_flow(silent=True)
            except Exception: pass
            time.sleep(max(1, int(c["update_hours"])) * 3600)

    def extra(self, t, raw):
        """Дополнительные команды. None — не мои; "" — выполнено молча."""
        c, d = self.mem.cfg, self.mem.d
        # обновления
        if re.search(r"проверь\s+обновлен|есть\s+(?:ли\s+)?обновлен|обновлени\w+\s+есть", t):
            info, err = self.check_update()
            if err: return err
            if not info: return f"У тебя последняя версия — {VERSION}."
            self.pending = info; self.ui(self.show_update, info)
            return f"Есть обновление до версии {info['version']}. Скажи «обнови себя», и я поставлю."
        if re.search(r"обнови\s+(?:себя|нову)|обновись|установи\s+обновлени", t): return self.update_flow()
        if re.search(r"какая\s+(?:у\s+тебя\s+)?версия|твоя\s+версия", t): return f"Моя версия {VERSION}."
        # таймеры и напоминания
        if re.search(r"(какие|покажи|сколько)\s+(у меня\s+)?(таймер|напоминан)", t):
            now = time.time(); items = [x for x in self.timers if x["end"] > now]
            if not items: return "Активных таймеров нет."
            return ("Вот активные таймеры.", "\n".join(f"- {x['what'] or 'Таймер'}: осталось {fmt_dur(x['end'] - now)}" for x in items))
        if re.search(r"(отмени|сбрось|удали|останови)\s+(все\s+)?(мои\s+)?(таймер|напоминан)", t):
            n = len(self.timers)
            for x in self.timers: x["tm"].cancel()
            self.timers.clear(); return "Отменила." if n else "Таймеров и так нет."
        # только настоящие команды: «как сделать таймер в Unity» уйдёт к ИИ, а не сюда
        if re.match(r"(?:(?:поставь|засеки|запусти|установи|заведи|включи|сделай)\s+(?:мне\s+)?)?(?:таймер|будильник)|напомни|разбуди", t):
            sec, at = parse_duration(t), ""
            if not sec and (m := re.search(r"\b(?:в|на|к)\s+(\d{1,2})[:.\s](\d{2})\b", t)) and int(m[1]) < 24 and int(m[2]) < 60:
                n_ = time.localtime()
                goal = time.mktime((n_.tm_year, n_.tm_mon, n_.tm_mday, int(m[1]), int(m[2]), 0, 0, 0, -1))
                if goal <= time.time(): goal += 86400
                sec, at = int(goal - time.time()), f"{int(m[1])}:{int(m[2]):02d}"
            if not sec: return "На сколько? Например: «таймер на 5 минут», «напомни через час позвонить маме» или «разбуди меня в 7:30»."
            if sec > 86400: return "Максимум — сутки."
            what = re.sub(DUR_RE + r"|\b(?:в|на|к)\s+\d{1,2}[:.\s]\d{2}\b", " ", t)
            what = re.sub(r"^(?:\s*(?:напомни|разбуди|поставь|засеки|запусти|таймер|будильник|меня|мне|на|через|что|пожалуйста)\b)+", "", what)
            what = re.sub(r"\s+(?:через|на|в)\s*$", "", what).strip(" ,.")
            if at and not what: what = "пора вставать"
            end = time.time() + sec; tm = threading.Timer(sec, self.fire, args=(end,)); tm.daemon = True
            self.timers.append({"end": end, "what": what, "tm": tm}); tm.start()
            if at: return f"Поставила будильник на {at}."
            return f"Напомню {what} через {fmt_dur(sec)}." if what else f"Таймер на {fmt_dur(sec)} запущен."
        # калькулятор
        if m := re.match(r"(?:посчитай|вычисли|сколько будет|реши)\s+(.+)", t):
            if (r := calc(m[1])) is not None: return f"Получается {r}."
        # погода и курс валют
        if m := re.search(r"\bпогод[аеуы]\b(?:\s+(?:в|во|на|для)\s+(.+))?$", re.sub(r"\s+(?:сегодня|сейчас|на улице|завтра)$", "", t)):
            return self.weather((m[1] or "").strip() or c["city"])
        if m := re.search(r"курс\s+(доллар\w*|бакс\w*|евро|юан\w*|фунт\w*)", t):
            code = {"д": "USD", "б": "USD", "е": "EUR", "ю": "CNY", "ф": "GBP"}[m[1][0]]
            name = {"USD": "доллар", "EUR": "евро", "CNY": "юань", "GBP": "фунт"}[code]
            try: rub = requests.get(f"https://open.er-api.com/v6/latest/{code}", timeout=8).json()["rates"]["RUB"]
            except Exception: return "Не получилось узнать курс — проверь интернет."
            return "Сейчас один " + name + " стоит примерно " + f"{rub:.1f}".replace(".", ",") + " рубля."
        # заметки
        if m := re.match(r"(?:запиши|добавь|создай|сделай)\s+заметку,?\s*(?:что\s+)?(.+)", t):
            with self.mem.lock: d["notes"] = (d.get("notes", []) + [{"t": m[1], "d": time.strftime("%d.%m %H:%M")}])[-200:]
            self.mem.save(); return "Записала."
        if re.search(r"(удали|очисти|сотри)\s+(все\s+)?заметки", t): d["notes"] = []; self.mem.save(); return "Заметки удалены."
        if re.search(r"(покажи|прочитай|какие|мои|список)\s+(мои\s+)?заметк|список заметок", t):
            n = d.get("notes", [])
            return ("Вот твои заметки.", "\n".join(f"- {x['t']} ({x['d']})" for x in n)) if n else "Заметок пока нет."
        # игры и случайности
        if re.search(r"(брось|кинь|бросай)\s+(игральн\w+\s+)?(кубик|кость)", t): return f"Выпало {random.randint(1, 6)}."
        if re.search(r"(подбрось|брось|кинь)\s+монет", t): return random.choice(["Орёл.", "Решка."])
        if m := re.search(r"случайное число(?:\s+от\s+(\d+)\s+до\s+(\d+))?", t):
            a, b = sorted((int(m[1] or 1), int(m[2] or 100))); return f"Выпало {random.randint(a, b)}."
        if m := re.match(r"выбери\s+(?:между\s+|из\s+)?(.+?)\s+или\s+(.+)", t): return f"Выбираю: {random.choice([m[1], m[2]])}."
        # буфер обмена и выделение
        if re.search(r"(прочитай|озвучь|зачитай)\s+буфер", t):
            txt = self.on_main(self.clip) or ""
            return txt.strip()[:1500] or "Буфер обмена пуст."
        if re.search(r"(прочитай|озвучь|зачитай)\s+выделенн", t):
            txt = self.on_main(self.sel_text) or ""
            return txt.strip()[:1500] or "Ничего не выделено."
        if m := re.search(r"(перескажи|объясни|переведи|исправь|улучши|сократи)\s+(?:текст\s+|код\s+)?(?:из\s+)?(буфер\w*|выделенн\w+)", t):
            src = (self.on_main(self.clip if m[2].startswith("буфер") else self.sel_text) or "").strip()
            if not src: return "Там пусто. Скопируй или выдели текст и повтори."
            inst = {"перескажи": "Кратко перескажи", "объясни": "Объясни простыми словами",
                    "переведи": "Переведи на русский (если уже на русском — на английский)", "исправь": "Исправь ошибки в",
                    "улучши": "Улучши", "сократи": "Сократи"}[m[1]]
            return self.ask_ai(f"{inst} следующий текст:\n{src[:4000]}", learn=False)
        if re.search(r"скопируй\s+(последний\s+)?код", t):
            if not self.last_code: return "Кода пока не было."
            self.on_main(lambda: self.copy_text(self.last_code)); return "Скопировала код."
        if re.search(r"скопируй\s+(последний\s+)?(ответ|текст)", t):
            if not self.last_ai: return "Пока нечего копировать."
            self.on_main(lambda: self.copy_text(DETAILS_RE.sub("\n", self.last_ai))); return "Скопировала ответ."
        if re.search(r"очисти\s+(чат|экран)", t): self.ui(self.clear_chat); return ""
        if re.search(r"сохрани\s+(чат|диалог|переписку)", t): self.ui(self.after, 50, self.save_chat); return "Выбери, куда сохранить."
        if re.search(r"(?:сделай|сними|сделать|заскринь|сфотографируй|нужен)\s+(?:мне\s+)?(?:скриншот|скрин|снимок\s+экрана|экран)|^(?:скриншот|скрин)$|заскринь", t):
            return self.screenshot()
        # управление компьютером (Windows)
        if os.name == "nt":
            if re.search(r"заблокируй\s+(компьютер|пк|экран)", t): ctypes.windll.user32.LockWorkStation(); return "Блокирую."
            if re.fullmatch(r"пауза|поставь на паузу|продолжи", t) or re.search(r"(пауза|останови|продолжи)\s+(музык|трек|видео|воспроизведен)", t):
                self.press_key(0xB3); return "Готово."
            if re.search(r"следующ\w+\s+(трек|песн\w+|композиц\w+)|переключи трек", t): self.press_key(0xB0); return "Следующий."
            if re.search(r"предыдущ\w+\s+(трек|песн\w+|композиц\w+)", t): self.press_key(0xB1); return "Предыдущий."
            if m := re.search(r"(?:компьютер|системн\w+\s+громкост\w+)\s+(громче|тише)", t):
                self.press_key(0xAF if m[1] == "громче" else 0xAE, 5); return "Готово."
            if re.search(r"заглуши компьютер|(выключи|включи) звук на компьютере", t): self.press_key(0xAD); return "Готово."
        return None

    # ---------- файлы, папки, сценарии, зрение ----------
    def where(self, s):
        for pat, v in ((r"(?:на|в)\s+(?:моём\s+|моем\s+)?(?:рабоч\w+\s+стол\w*|столе)", "Desktop"), (r"в\s+(?:папк\w+\s+)?документ\w*", "Documents"),
                       (r"в\s+(?:папк\w+\s+)?загрузк\w*", "Downloads"), (r"в\s+(?:папк\w+\s+)?(?:картинк\w*|изображени\w*)", "Pictures")):
            if m := re.search(pat, s, re.I): return (s[:m.start()] + " " + s[m.end():]).strip(), known_dir(v)
        return s, Path(self.mem.cfg["work_dir"])

    def find_files(self, name, limit=8):
        name = name.strip().strip('"«»')
        if os.path.isabs(name) and os.path.exists(name): return [name]
        low, t0, out = name.lower(), time.time(), []
        for r in [Path(self.mem.cfg["work_dir"])] + [known_dir(x) for x in ("Desktop", "Documents", "Downloads", "Pictures")]:
            base = len(r.parts)
            for d, dirs, files in os.walk(r):
                names = files + dirs
                if len(Path(d).parts) - base >= 3: dirs[:] = []
                out += [os.path.join(d, f) for f in names if low in f.lower()]
                if len(out) >= limit or time.time() - t0 > 4: return out[:limit]
        return out

    def gen_file(self, desc, p):
        p = p if p.suffix else p.with_suffix(".py")
        try:
            r = self.post_ai([{"role": "user", "content": f"Напиши код: {desc}. Целевой файл: {p.name}. Ответь ТОЛЬКО кодом одним блоком ``` без пояснений."}])
            txt = r.json()["choices"][0]["message"]["content"]
        except Exception: return "Не получилось сгенерировать код — проверь интернет."
        m = re.search(r"```[\w+#-]*\n(.*?)```", txt, re.S); code = (m[1] if m else txt).strip("\n")
        p = unique_path(p); p.parent.mkdir(parents=True, exist_ok=True); p.write_text(code + "\n", "utf-8")
        self.last_code, self.last_path = code, str(p)
        return (f"Готово, файл {p.name} создан.", f"`{p}`\n\n```{p.suffix[1:]}\n{code[:4000]}\n```")

    # ---------- создание документов: txt / md / html / csv / docx / pdf ----------
    def ai_text(self, prompt):
        try: return self.post_ai([{"role": "user", "content": prompt}]).json()["choices"][0]["message"]["content"].strip()
        except Exception: return ""

    @staticmethod
    def html_doc(body, title="Документ"):
        ps = "".join(f"<p>{htmllib.escape(x)}</p>" for x in body.split("\n") if x.strip())
        return (f"<!doctype html><html><head><meta charset='utf-8'><title>{htmllib.escape(title)}</title></head>"
                f"<body style=\"font-family:'Segoe UI',Arial,sans-serif;font-size:14pt;line-height:1.55;margin:36px\">{ps}</body></html>")

    def write_docx(self, p, body):
        paras = "".join(f'<w:p><w:r><w:t xml:space="preserve">{htmllib.escape(x)}</w:t></w:r></w:p>' for x in body.split("\n"))
        hdr = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", hdr + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                       '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                       '<Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" '
                       'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
            z.writestr("_rels/.rels", hdr + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                       '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
                       'Target="word/document.xml"/></Relationships>')
            z.writestr("word/document.xml", hdr + '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                       f"<w:body>{paras}</w:body></w:document>")

    def write_pdf(self, p, body):
        """1) печать HTML через Edge/Chrome без окна (есть на любом Windows), 2) запасной вариант — Pillow."""
        tmp = HOME / "pdf_tmp"; tmp.mkdir(parents=True, exist_ok=True)
        h = tmp / "doc.html"; h.write_text(self.html_doc(body, p.stem), "utf-8")
        pf = [os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
              os.environ.get("LocalAppData", "")]
        for exe in [os.path.join(b, r) for b in pf if b for r in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe")]:
            if not os.path.exists(exe): continue
            try:
                subprocess.run([exe, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={tmp / 'profile'}",
                                f"--print-to-pdf={p}", h.as_uri()], timeout=45, capture_output=True, creationflags=0x08000000 if os.name == "nt" else 0)
            except Exception: pass
            if p.exists() and p.stat().st_size > 500: return
        from PIL import Image, ImageDraw, ImageFont
        font = None
        for f in (r"C:\Windows\Fonts\arial.ttf", "arial.ttf", "DejaVuSans.ttf"):
            try: font = ImageFont.truetype(f, 28); break
            except Exception: pass
        if font is None: raise RuntimeError("не нашла шрифт для PDF")
        import textwrap
        lines = [w for x in body.split("\n") for w in (textwrap.wrap(x, 62) or [""])]
        W, H, per = 1240, 1754, 38
        pages = []
        for i in range(0, max(1, len(lines)), per):
            im = Image.new("RGB", (W, H), "white"); dr = ImageDraw.Draw(im)
            for j, ln in enumerate(lines[i:i + per]): dr.text((100, 100 + j * 42), ln, fill="black", font=font)
            pages.append(im)
        pages[0].save(p, "PDF", resolution=150, save_all=True, append_images=pages[1:])

    def write_doc(self, p, body, ext):
        if ext == "docx": return self.write_docx(p, body)
        if ext == "pdf": return self.write_pdf(p, body)
        if ext == "html": body = self.html_doc(body, p.stem)
        p.write_text(body, encoding="utf-8-sig" if ext in ("txt", "csv") else "utf-8")

    def make_docs(self, raw):
        t = raw.lower(); kinds = []
        for pat, ext in ((r"\bpdf\b|пдф|пэ\s?дэ\s?эф", "pdf"), (r"docx|ворд|\bword\b", "docx"), (r"markdown|маркдаун|\bmd\b", "md"),
                         (r"html|веб-?страниц", "html"), (r"\bcsv\b", "csv"), (r"текстов\w+|\btxt\b|блокнот|обычн\w+\s+файл|\bфайл\b|документ", "txt")):
            if re.search(pat, t) and ext not in kinds: kinds.append(ext)
        if "txt" in kinds and len(kinds) > 1 and not re.search(r"текстов\w+|\btxt\b|блокнот", t): kinds.remove("txt")   # «файл» в «pdf файл» — не txt
        if not kinds: kinds = ["txt"]
        _, base = self.where(raw)
        m = re.search(r"(?:называ\w+|название|под\s+названием|с\s+названием|под\s+именем)\s+[«\"']?(.+?)[»\"']?(?:\s+(?:и|с|где|на|в|со)\s|[,.!]|$)", raw, re.I)
        name = safe_name(m[1]) if m else ""
        body = None
        if m := re.search(r"(?:с\s+текстом|с\s+содержимым|где\s+написано|со\s+словами|напиши\s+в\s+(?:нём|нем|него)|внутри)[:\s]+(.+)$", raw, re.I | re.S): body = m[1].strip()
        doc = getattr(self, "last_doc", None)
        if body is None and doc and re.search(r"теперь|тоже|ещё|еще|из\s+(?:него|неё|этого|того)|такой\s+же|а\s+потом|то\s+же", t):
            body, name = doc["body"], name or doc["name"]                      # «теперь сделай pdf» — берём текст прошлого файла
        if body is None:
            topic = re.search(r"(?:про|на\s+тему|о\s+том,?\s+(?:как|что))\s+(.+?)(?:\s+и\s+(?:сохрани|сделай|создай)|[.!]|$)", raw, re.I)
            body = self.ai_text("Напиши содержимое файла" + (f" на тему: {topic[1]}" if topic else " — что-нибудь короткое и приятное, 3–5 предложений")
                                + ". Выведи ТОЛЬКО текст файла на русском, без пояснений, без заголовка «Файл» и без markdown.") or "Привет! Этот файл создала Нова."
        name = name or time.strftime("Нова %Y-%m-%d %H-%M")
        made, errs = [], []
        for ext in kinds:
            p = unique_path(base / f"{name}.{ext}")
            try: p.parent.mkdir(parents=True, exist_ok=True); self.write_doc(p, body, ext); made.append(p)
            except Exception as ex: errs.append(f"{ext}: {ex}")
        if made: self.last_path = str(made[-1]); self.last_doc = {"body": body, "name": name}
        if not made: return "Не получилось создать файл: " + "; ".join(errs)
        card = "\n".join(f"- `{x}`" for x in made) + ("\n\nНе вышло: " + "; ".join(errs) if errs else "") + "\n\nКлик по пути открывает файл. Скажи «открой его»."
        return ((f"Готово, создала {len(made)} файла." if len(made) > 1 else f"Готово, создала файл {made[0].name}.") + f" Лежит здесь: {made[0].parent.name}.", card)

    def run_macro(self, name, steps):
        if self.macro_depth >= 2: return "Сценарии вызывают друг друга по кругу — останавливаюсь."
        self.macro_depth += 1; log = []
        try:
            for s in steps:
                if s == name: continue
                try: res = self.route(s)
                except Exception as ex: res = f"ошибка: {ex}"
                if isinstance(res, tuple): res = res[0]
                log.append(f"- {s} → {res or 'ок'}"); time.sleep(0.8)
        finally: self.macro_depth -= 1
        return (f"Сценарий «{name}» выполнен.", "\n".join(log))

    def confirm(self, msg, force=False):
        if not force and not self.mem.cfg["confirm_actions"] and not getattr(_TL, "remote", False): return True

        def ask():
            self.show_front()
            box = QMessageBox(self); box.setIcon(QMessageBox.Icon.Question); box.setWindowTitle(tr("Подтверждение")); box.setText(tr(msg))
            box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            tm = QTimer(box); tm.setSingleShot(True); tm.timeout.connect(box.reject); tm.start(85000)      # не ответили: окно закроется само
            res = box.exec(); box.deleteLater()
            yes = QMessageBox.StandardButton.Yes
            return int(res) == int(getattr(yes, "value", yes))
        return bool(self.on_main(ask, timeout=100))

    def extra2(self, t, raw):
        """Файлы, папки, поиск, сценарии, зрение, список окон. None — не мои."""
        c, d = self.mem.cfg, self.mem.d
        r_ = re.sub(r"^\s*(?:эй\s+)?" + re.escape(c["name"]) + r"[, ]+", "", raw.strip(), flags=re.I)
        if re.fullmatch(r"(стоп|отбой|хватит|достаточно|отмена)", t): self.conv_until = 0; return "Хорошо, я на связи."
        if re.fullmatch(r"(спасибо|благодарю|спасибо большое)", t): self.conv_until = 0; return "Всегда пожалуйста!"
        # сценарии: «создай сценарий работа: открой дискорд, открой хром» → потом просто «работа»
        mac = d.setdefault("macros", {})
        if t in mac: return self.run_macro(t, mac[t])
        if m := re.match(r"(?:выполни|запусти|включи)\s+(?:сценарий|макрос)\s+(.+)", t):
            return self.run_macro(m[1], mac[m[1]]) if m[1] in mac else f"Не нашла сценарий «{m[1]}»."
        if m := re.match(r"(?:создай|добавь|сохрани)\s+(?:сценарий|макрос)\s+(.+?)\s*(?::|—|\s-\s|\sэто\s)\s*(.+)", t):
            steps = [s.strip() for s in re.split(r"\s*(?:;|,|\bпотом\b|\bзатем\b)\s*", m[2]) if s.strip()]
            if not steps: return "Какие шаги? Например: «создай сценарий работа: открой дискорд, открой хром»."
            with self.mem.lock: mac[m[1].strip()] = steps
            self.mem.save(); return f"Сценарий «{m[1].strip()}» сохранён, шагов: {len(steps)}. Чтобы запустить, скажи «{m[1].strip()}»."
        if re.search(r"(мои|покажи|список)\s+(мои\s+)?(сценарии|макросы)", t):
            return ("Вот твои сценарии.", "\n".join(f"- **{k}:** {', '.join(v)}" for k, v in mac.items())) if mac else "Сценариев пока нет."
        if m := re.match(r"(?:удали|убери)\s+(?:сценарий|макрос)\s+(.+)", t):
            if m[1] in mac: del mac[m[1]]; self.mem.save(); return "Удалила."
            return "Такого сценария нет."
        # папки и пути
        if (m := re.match(r"(?:открой|покажи|зайди в)\s+(?:мне\s+)?(?:папку\s+)?(?:мои\s+)?(загрузки|документы|рабочий стол|картинки|изображения|музыку?|видео|скриншоты)"
                          r"(?:\s+пожалуйста)?$", t)) and t != "покажи рабочий стол":      # «покажи рабочий стол» = свернуть окна
            top, _, rest = KNOWN[m[1]].partition("/")
            return f"Открываю {m[1]}." if self.open_path(known_dir(top) / rest) else "Такой папки ещё нет."
        if re.match(r"(?:открой|покажи)\s+(?:папку\s+нова|рабочую\s+папку|мои\s+файлы)$", t):
            Path(c["work_dir"]).mkdir(parents=True, exist_ok=True); return "Открываю." if self.open_path(c["work_dir"]) else "Не получилось."
        if re.match(r"(?:открой|покажи)\s+(?:папку\s+)?(?:сохран\w+\s+чат\w*|папку\s+чатов)$", t):
            Path(c["autosave_dir"]).mkdir(parents=True, exist_ok=True); return "Открываю." if self.open_path(c["autosave_dir"]) else "Не получилось."
        if re.fullmatch(r"(?:открой|запусти|покажи|открой-ка)\s+(?:мне\s+)?(?:этот|тот|последний|последнюю|его|её|ещё раз)?\s*"
                        r"(?:файл|скриншот|скрин|снимок|картинку|путь|документ|результат|созданный файл)?(?:\s+пожалуйста)?", t) and re.search(
                r"этот|тот|последн|его|её|файл|скриншот|скрин|снимок|картинк|путь|документ|результат", t):
            shot = bool(re.search(r"скриншот|скрин|снимок|картинк", t))
            p = (self.last_shot or "") if shot else (self.last_path or self.last_shot)
            if shot and not p:                                           # после перезапуска: берём самый свежий скриншот из папки
                fs = sorted((known_dir("Pictures") / "Nova").glob("screen_*.png"), reverse=True)
                p = str(fs[0]) if fs else ""
            return ("Открываю." if self.open_path(p) else "Файл не открылся — возможно, его уже удалили.") if p else "Я пока ничего не создавала и не показывала."
        if re.search(r"(?:открой|покажи)\s+(?:файл\s+|путь\s+|картинку\s+|скриншот\s+)?(?:из|в)\s+буфер\w*", t):
            clip = (self.on_main(self.clip) or "").strip()
            m = PATH_RE.search(clip)
            return "Открываю." if m and self.open_path(m[0].rstrip(".,;:)")) else "В буфере обмена нет пути к существующему файлу."
        if re.search(r"(?:опиши|что\s+на|посмотри\s+на)\s+(?:эту\s+)?(?:картинк\w*|фото\w*|изображени\w*|скриншот\w*).*(?:в|из)\s+буфер\w*", t):
            def grab():
                im = QApplication.clipboard().image()
                if im.isNull(): return None
                (HOME / "attach").mkdir(parents=True, exist_ok=True)
                p = HOME / "attach" / time.strftime("clip_%Y%m%d_%H%M%S.png"); im.save(str(p)); return str(p)
            p = self.on_main(grab)
            if not p: return "В буфере обмена нет картинки."
            return self.ask_ai(r_ if len(r_) > 25 else "Подробно опиши, что на этой картинке.", learn=False, att={"img": [p], "file": []})
        if re.search(r"покажи\s+(?:его\s+|файл\s+)?в\s+папке|где\s+(?:он|файл)\s+лежит", t):
            return "Показываю." if self.last_path and self.open_path(self.last_path, True) else "Пока нечего показывать."
        if m := re.match(r"(?:открой|запусти)\s+([a-z]:\\.+)$", t): return "Открываю." if self.open_path(m[1]) else "Такого пути нет."
        if re.fullmatch(r"скопируй\s+(?:этот\s+)?путь", t): self.on_main(lambda: self.copy_text(self.last_path)); return "Путь скопирован."
        if m := re.match(r"скопируй\s+(?:последний\s+)?скриншот(?:\s+(как файл))?$|скопируй\s+(?:этот\s+)?файл$", t):
            p = self.last_shot if "скриншот" in t else self.last_path
            if not p: return "Нечего копировать."
            ok = self.clip_file(p) if ("как файл" in t or "скриншот" not in t) else self.clip_image(p)
            return "Скопировала, вставляй через Ctrl+V." if ok else "Не получилось скопировать."
        # создание и чтение файлов (по умолчанию — папка из настроек, можно «на рабочем столе», «в документах»)
        if (re.search(r"(?:создай|сделай|напиши|сохрани|оформи|подготовь|накидай|запиши)\b.{0,80}?(?:файл|документ|pdf|пдф|docx|ворд|\bword\b|\btxt\b)", t)
                and not re.search(r"сценари|макрос|\bкод\b|скрипт|программ|сайт|страниц|ответ|\bчат|диалог|переписк|(?:создай|сделай)\s+(?:новую\s+)?папк", t)):
            return self.make_docs(r_)
        r2, base = self.where(r_)
        if m := re.match(r"(?:создай|сделай)\s+папку\s+(.+)$", r2, re.I):
            p = unique_path(base / safe_name(m[1])); p.mkdir(parents=True, exist_ok=True); self.last_path = str(p)
            return ("Папка создана.", f"`{p}`")
        if m := re.match(r"(?:создай|сделай)\s+(?:пустой\s+)?(?:текстовый\s+)?(?:файл|документ)\s+(.+?)(?:\s+(?:с\s+текстом|с\s+содержимым|где\s+написано)\s+(.+))?$", r2, re.I | re.S):
            p = base / safe_name(m[1]); p = unique_path(p if p.suffix else p.with_suffix(".txt"))
            p.parent.mkdir(parents=True, exist_ok=True); p.write_text(m[2] or "", "utf-8"); self.last_path = str(p)
            return (f"Файл {p.name} создан.", f"`{p}`")
        if m := re.match(r"допиши\s+в\s+файл\s+([^:]+):\s*(.+)$", r2, re.I | re.S):
            fs = self.find_files(m[1])
            if not fs: return f"Файл «{m[1].strip()}» не нашла."
            with open(fs[0], "a", encoding="utf-8") as f: f.write("\n" + m[2].strip() + "\n")
            self.last_path = fs[0]; return ("Дописала.", f"`{fs[0]}`")
        if m := re.match(r"сохрани\s+(?:последний\s+)?(код|ответ)\s+(?:в\s+файл\s+)?(.+)$", r2, re.I):
            code = m[1].lower() == "код"; body = self.last_code if code else DETAILS_RE.sub("\n", self.last_ai)
            if not body: return "Пока нечего сохранять."
            p = base / safe_name(m[2]); p = unique_path(p if p.suffix else p.with_suffix(".py" if code else ".txt"))
            p.parent.mkdir(parents=True, exist_ok=True); p.write_text(body + "\n", "utf-8"); self.last_path = str(p)
            return (f"Сохранила в {p.name}.", f"`{p}`")
        if m := re.match(r"(?:напиши|создай|сделай)\s+(?:мне\s+)?(?:код|скрипт|программу|страницу|сайт)\s+(.+?)\s+(?:и\s+)?(?:сохрани\s+)?в\s+файл\s+(.+)$", r2, re.I | re.S):
            return self.gen_file(m[1], base / safe_name(m[2]))
        if m := re.match(r"(?:прочитай|покажи\s+содержимое|что\s+в)\s+файл\w*\s+(.+)$", t):
            fs = self.find_files(m[1])
            if not fs: return f"Файл «{m[1]}» не нашла."
            txt = read_file_text(fs[0], 3000); self.last_path = fs[0]
            return ("Вот содержимое файла.", f"`{fs[0]}`\n\n```\n{txt}\n```") if txt else "Этот тип файла я прочитать не могу."
        if m := re.match(r"(?:открой|запусти)\s+файл\s+(.+)$", t):
            fs = self.find_files(m[1]); return "Открываю." if fs and self.open_path(fs[0]) else f"Не нашла файл «{m[1]}»."
        if m := re.match(r"(?:найди|поищи)\s+(?:мой\s+)?файл\w*\s+(.+)$", t):
            fs = self.find_files(m[1])
            if not fs: return f"Файлов «{m[1]}» не нашла."
            self.last_path = fs[0]; return (f"Нашла: {len(fs)}.", "\n".join(f"- `{f}`" for f in fs))
        # зрение и окна
        if m := re.match(r"(?:посмотри|глянь|взгляни)\s+на\s+(?:мой\s+)?экран(?:\s+и\s+(.+))?$", t): return self.look(m[1] or "")
        if (re.search(r"экран\w*|монитор\w*|дисплей\w*|рабоч\w+\s+стол\w*|что\s+ты\s+видишь", t)
                and re.search(r"видиш|вижу|посмотри|глянь|взгляни|опиши|прочитай|что\s+(?:у\s+меня\s+)?(?:сейчас\s+)?(?:на|происходит|там)|что\s+ты\s+видишь", t)
                and not re.search(r"сделай|создай|открой|перейди|переключ|сверни|скриншот|закрой|покажи\s+рабоч", t)):
            return self.look(r_)
        if re.search(r"какие\s+(?:окна|программы|приложения)\s+открыты|что\s+(?:у\s+меня\s+)?открыто|список\s+окон|что\s+запущено", t):
            if os.name != "nt": return "Список окон работает только в Windows."
            here, other = list_windows(); q = lambda s: s[:80].replace("`", "'")
            L = ["**На этом рабочем столе:**"] + [f"- {q(x)}" for x in here[:25]]
            if other: L += ["", "**На других столах:**"] + [f"- {q(x)}" for x in other[:25]]
            return (f"Открыто окон: {len(here)} на этом столе и {len(other)} на других.", "\n".join(L))
        return None

    # ---------- мышь, клавиатура, рабочие столы, система ----------
    def act(self, fn, msg):
        if not self.mem.cfg["allow_control"]: return "Управление мышью и клавиатурой выключено в настройках."
        fn(); return msg

    def type_text(self, s):
        send_text(s)

    def desk(self, step): key_combo(0x5B, 0x11, 0x27 if step > 0 else 0x25); time.sleep(0.3)

    def desk_to(self, n):
        for _ in range(12): key_combo(0x5B, 0x11, 0x25); time.sleep(0.12)
        for _ in range(max(0, min(n, 9) - 1)): key_combo(0x5B, 0x11, 0x27); time.sleep(0.2)

    def extra3(self, t, raw):
        c = self.mem.cfg
        if os.name != "nt": return None
        r_ = re.sub(r"^\s*(?:эй\s+)?" + re.escape(c["name"]) + r"[, ]+", "", raw.strip(), flags=re.I)
        # рабочие столы: смена, создание, закрытие, обзор
        if re.fullmatch(r"(?:сверни|скрой)\s+(?:все\s+)?окна|сверни всё|покажи\s+рабочий\s+стол", t): return self.act(lambda: key_combo(0x5B, 0x44), "Свернула всё.")
        if re.search(r"обзор\s+задач|все\s+(?:рабочие\s+)?столы|покажи\s+столы", t): return self.act(lambda: key_combo(0x5B, 0x09), "Показываю все столы.")
        if re.search(r"закрой\s+(?:этот\s+)?(?:виртуальный\s+)?(?:рабочий\s+)?стол\b", t):
            return self.act(lambda: key_combo(0x5B, 0x11, 0x73), "Закрываю рабочий стол.") if self.confirm("Закрыть текущий виртуальный рабочий стол? Окна уедут на соседний.") else "Не закрываю."
        if re.search(r"(?:создай|добавь|открой)\s+(?:новый\s+)?(?:виртуальный\s+)?(?:рабочий\s+)?стол\b|новый\s+(?:виртуальный\s+)?(?:рабочий\s+)?стол\b", t):
            return self.act(lambda: key_combo(0x5B, 0x11, 0x44), "Создала новый рабочий стол.")
        if m := re.search(r"(следующ\w+|предыдущ\w+|прошл\w+|левый|правый)\s+(?:рабочий\s+)?стол\b", t):
            return self.act(lambda: self.desk(1 if m[1].startswith(("след", "прав")) else -1), "Переключаю.")
        if m := re.search(r"(?:свайп\w*|пролистни|переключись|перейди)\s+(?:на\s+)?(?:рабочий\s+стол\s+)?(влево|вправо|назад|вперёд|вперед)", t):
            return self.act(lambda: self.desk(1 if m[1] in ("вправо", "вперёд", "вперед") else -1), "Готово.")
        if m := re.search(r"стол\s+(?:номер\s+)?(\d)\b|\b(\d)(?:-?й)?\s+(?:рабочий\s+)?стол\b", t):
            return self.act(lambda: self.desk_to(int(m[1] or m[2])), f"Перехожу на стол {m[1] or m[2]}.")
        o = {"перв": 1, "втор": 2, "трет": 3, "четв": 4, "пят": 5, "шест": 6}
        if m := re.search(r"(перв|втор|трет|четв|пят|шест)\w*\s+(?:рабочий\s+)?стол\b", t):
            return self.act(lambda: self.desk_to(o[m[1]]), f"Перехожу на стол {o[m[1]]}.")
        # окна
        if re.fullmatch(r"закрой\s+(?:это\s+|текущее\s+)?окно", t): return self.act(lambda: key_combo(0x12, 0x73), "Закрываю окно.")
        if re.fullmatch(r"сверни\s+(?:это\s+)?окно", t): return self.act(lambda: (key_combo(0x5B, 0x28), time.sleep(0.25), key_combo(0x5B, 0x28)), "Свернула.")
        if re.fullmatch(r"разверни\s+(?:это\s+)?окно|окно\s+на\s+весь\s+экран", t): return self.act(lambda: key_combo(0x5B, 0x26), "Развернула.")
        if m := re.search(r"(?:прижми\s+)?окно\s+(влево|вправо)", t): return self.act(lambda: key_combo(0x5B, 0x25 if m[1] == "влево" else 0x27), "Готово.")
        if re.search(r"(?:переключись|перейди)\s+(?:на\s+)?(?:другое|предыдущее|прошлое)\s+окно|альт\s*таб", t): return self.act(lambda: key_combo(0x12, 0x09), "Переключаю.")
        # мышь и клавиатура
        if re.fullmatch(r"(?:кликни|клик|щёлкни|щелкни|нажми)(?:\s+мышкой)?", t): return self.act(lambda: mouse_click(), "Клик.")
        if re.search(r"правый\s+клик|кликни\s+правой|правой\s+кнопкой", t): return self.act(lambda: mouse_click("right"), "Правый клик.")
        if re.search(r"двойной\s+клик|кликни\s+дважды|дважды\s+кликни", t): return self.act(lambda: mouse_click("left", 2), "Двойной клик.")
        if m := re.search(r"(?:подвинь|сдвинь|передвинь|двигай)\s+(?:мышь|мышку|курсор)\s+(вверх|вниз|влево|вправо)(?:\s+на\s+(\d+))?", t):
            n = int(m[2] or 200); dx, dy = {"вверх": (0, -n), "вниз": (0, n), "влево": (-n, 0), "вправо": (n, 0)}[m[1]]
            return self.act(lambda: mouse_move(max(0, mouse_pos()[0] + dx), max(0, mouse_pos()[1] + dy)), "Готово.")
        if m := re.search(r"(?:мышь|мышку|курсор)\s+(?:в|на)\s+(центр|левый верхний угол|правый верхний угол|левый нижний угол|правый нижний угол)", t):
            w, h = screen_size()
            pts = {"центр": (w // 2, h // 2), "левый верхний угол": (5, 5), "правый верхний угол": (w - 5, 5),
                   "левый нижний угол": (5, h - 5), "правый нижний угол": (w - 5, h - 5)}
            return self.act(lambda: mouse_move(*pts[m[1]]), "Готово.")
        if m := re.search(r"(?:кликни|нажми)\s+(?:в|по)\s+(?:точк\w+\s+)?(\d+)[,\s]+(\d+)", t):
            return self.act(lambda: (mouse_move(int(m[1]), int(m[2])), time.sleep(0.1), mouse_click()), "Кликнула.")
        if m := re.search(r"(?:прокрути|скролль|пролистай)\s+(вниз|вверх)(?:\s+на\s+(\d+))?", t):
            return self.act(lambda: mouse_wheel((-120 if m[1] == "вниз" else 120) * int(m[2] or 5)), "Прокручиваю.")
        if re.search(r"где\s+(?:мышь|мышка|курсор)", t): x, y = mouse_pos(); return f"Курсор в точке {x}, {y}."
        if m := re.match(r"(?:напечатай|набери|введи|впиши)\s+(.+)$", r_, re.I | re.S): return self.act(lambda: self.type_text(m[1]), "Напечатала.")
        if m := re.match(r"нажми\s+(.+)$", t):
            names = [x for x in re.split(r"\s*\+\s*|\s+плюс\s+|\s+", re.sub(r"\b(?:кнопку|клавишу|клавиши|на)\b", " ", m[1]).strip()) if x]
            vks = [vk_of(x) for x in names]
            if not names or None in vks:
                bad = names[vks.index(None)] if None in vks else ""
                return f"Не знаю клавишу «{bad}». Клики по надписям на экране я пока не умею — зато могу «кликни в точке 500 300» или «нажми ctrl+shift+esc»."
            return self.act(lambda: key_combo(*vks), "Нажала " + "+".join(names) + ".")
        # система
        if m := re.search(r"(?:громкость|звук)\s+(?:компьютера|системы|на компьютере|windows)\s+(?:на\s+)?(\d+)", t):
            n = max(0, min(100, int(m[1]))); return self.act(lambda: (self.press_key(0xAE, 50), self.press_key(0xAF, round(n / 2))), f"Громкость {n}.")
        if m := re.search(r"яркость\s+(?:экрана\s+)?(?:на\s+)?(\d+)", t):
            n = max(0, min(100, int(m[1])))
            ok = self.ps(f"(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,{n})")
            return f"Яркость {n} процентов." if ok else "Не получилось: яркость так меняется только на ноутбуках."
        if re.search(r"проверь\s+интернет|есть\s+(?:ли\s+)?интернет|пинг", t):
            t0 = time.time()
            try: requests.get("https://www.google.com/generate_204", timeout=5)
            except Exception: return "Интернета нет или он очень нестабильный."
            return f"Интернет работает, отклик около {int((time.time() - t0) * 1000)} миллисекунд."
        if re.search(r"(?:какой|мой|узнай)\s+(?:у\s+меня\s+)?(?:ip|айпи)", t):
            import socket
            try: ext = requests.get("https://api.ipify.org", timeout=6).text.strip()
            except Exception: ext = "не удалось узнать"
            try: loc = socket.gethostbyname(socket.gethostname())
            except Exception: loc = "?"
            return (f"Внешний айпи: {ext}.", f"- **Внешний:** `{ext}`\n- **Локальный:** `{loc}`")
        if re.search(r"к\s+какому\s+(?:wi-?fi|вайфаю|вай-фаю)|какой\s+(?:у\s+меня\s+)?(?:wi-?fi|вайфай)", t):
            try:
                out = subprocess.check_output(["netsh", "wlan", "show", "interfaces"], text=True, errors="ignore", creationflags=0x08000000, timeout=8)
                s = re.search(r"^\s*SSID\s*:\s*(.+)$", out, re.M)
                return f"Ты подключён к сети {s[1].strip()}." if s else "Wi-Fi сейчас не подключён."
            except Exception: return "Не получилось узнать сеть."
        if m := re.match(r"открой\s+настройки\s+(\S+)", t):
            if m[1] in SETTINGS_PAGES: os.startfile("ms-settings:" + SETTINGS_PAGES[m[1]]); return "Открываю настройки."
        if m := re.match(r"(?:закрой|завершить|убей|останови)\s+(?:программу\s+|приложение\s+|процесс\s+)?(.+)$", t):
            name = ALIASES.get(m[1].strip(), m[1].strip()).lower().replace(".exe", "")
            safe = {"explorer", "winlogon", "csrss", "system", "svchost", "lsass", "services", "dwm", "wininit", "smss"}
            procs = [p for p in psutil.process_iter(["name"]) if name in (p.info["name"] or "").lower() and p.pid != os.getpid()
                     and (p.info["name"] or "").lower().replace(".exe", "") not in safe]
            if not procs: return f"Не вижу запущенной программы «{m[1]}»."
            if not c["allow_power"]: return "Закрытие программ выключено в настройках."
            names = sorted({p.info["name"] for p in procs})
            if not self.confirm(f"Закрыть: {', '.join(names)}?\nНесохранённые данные могут пропасть."): return "Хорошо, не закрываю."
            for p in procs:
                try: p.terminate()
                except Exception: pass
            return f"Закрыла: {', '.join(names)}."
        if m := re.search(r"(выключи|перезагрузи)\s+(?:компьютер|пк)(?:\s+через\s+(\d+)\s*(мин\w*|час\w*))?", t):
            if not c["allow_power"]: return "Управление питанием выключено в настройках."
            sec = max(10, int(m[2]) * (3600 if m[3].startswith("час") else 60)) if m[2] else 10
            if not self.confirm(f"{'Выключить' if m[1] == 'выключи' else 'Перезагрузить'} компьютер через {fmt_dur(sec)}?", force=True): return "Хорошо, не трогаю."
            subprocess.run(["shutdown", "/s" if m[1] == "выключи" else "/r", "/t", str(sec)], creationflags=0x08000000)
            return f"Через {fmt_dur(sec)}. Передумаешь — скажи «отмени выключение»."
        if re.search(r"отмени\s+(?:выключение|перезагрузку)", t): subprocess.run(["shutdown", "/a"], creationflags=0x08000000); return "Отменила."
        if re.search(r"спящий\s+режим|усыпи\s+компьютер|режим\s+сна", t):
            if not c["allow_power"]: return "Управление питанием выключено в настройках."
            if not self.confirm("Перевести компьютер в спящий режим?", force=True): return "Хорошо."
            subprocess.Popen(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"]); return "Спокойной ночи."
        if re.search(r"выйди\s+из\s+(?:системы|учётки|учетки)", t):
            if not c["allow_power"]: return "Управление питанием выключено в настройках."
            if not self.confirm("Выйти из учётной записи Windows?", force=True): return "Хорошо."
            subprocess.run(["shutdown", "/l"], creationflags=0x08000000); return "Выхожу."
        if re.search(r"очисти\s+корзину", t):
            if not c["allow_power"]: return "Это выключено в настройках."
            if not self.confirm("Очистить корзину? Файлы удалятся без возможности восстановления.", force=True): return "Хорошо, не трогаю."
            return "Корзина очищена." if self.ps("Clear-RecycleBin -Force -ErrorAction SilentlyContinue") else "Не получилось очистить."
        if m := re.match(r"(?:выполни|запусти)\s+команду\s+(.+)$", r_, re.I | re.S):
            if not c["allow_shell"]: return "Команды терминала выключены. Включи «Разрешить команды терминала» в настройках."
            cmd = m[1].strip()
            if not self.confirm(f"Выполнить команду в терминале?\n\n{cmd}", force=True): return "Не выполняю."
            try: out = subprocess.run(cmd, shell=True, capture_output=True, text=True, errors="ignore", timeout=30, creationflags=0x08000000, cwd=str(Path.home()))
            except subprocess.TimeoutExpired: return "Команда шла дольше 30 секунд — остановила."
            return (f"Готово, код {out.returncode}.", "```\n" + (((out.stdout or "") + (out.stderr or "")).strip() or "(пусто)")[:3000] + "\n```")
        return None

    # ---------- голос ----------
    def do_skip(self):
        self.speaker.skip.set(); self.stop_rec.set()
        try: pygame.mixer.music.stop()
        except Exception: pass

    def say(self, speak, card=None):
        speak = tr(speak); card = tr(card) if card else card
        sp = self.speaker; sp.begin()
        try:
            for s in split_long(sentences(speak)): sp.feed(s)
        finally: sp.end(card)

    # ---------- ввод ----------
    def on_enter(self):
        text, att = self.entry.text().strip(), self.att
        if not text and not (att["img"] or att["file"]): return
        self.entry.clear(); self.att = {"img": [], "file": []}; self.refresh_att()
        threading.Thread(target=self.send, args=(text or "Посмотри вложения и расскажи, что в них.", att), daemon=True).start()

    def send(self, text, att=None):
        """Текст из строки ввода: прерывает прослушивание, чтобы напечатанное не потерялось."""
        self.hold = True
        try:
            if self.is_busy() and self.state_ in ("waiting", "listening"):
                self.stop_rec.set()
                for _ in range(40):
                    if not self.is_busy(): break
                    time.sleep(0.1)
            if self.is_busy():
                self.flash("Я ещё занята ответом — повтори через секунду", 3000); return
            self.pipeline(text, att)
        finally: self.hold = False

    def start_voice(self):
        if self.mem.cfg["wake"] and not self.is_busy() and self.state_ == "waiting":      # клик по шару = «говори сейчас, имя не нужно»
            self.conv_until = time.time() + 15; self.flash("Слушаю — имя говорить не нужно", 4000); return
        threading.Thread(target=self.pipeline, daemon=True).start()

    # ---------- отклик на имя ----------
    def strip_name(self, text):
        c = self.mem.cfg
        names = {c["name"].strip().lower()} | {x.strip().lower() for x in re.split(r"[,;]", c["wake_aliases"]) if x.strip()}
        words = text.split()

        def close(s, n): return s == n or SequenceMatcher(None, s, n).ratio() >= (0.9 if len(n) <= 5 else 0.82)   # «нового» ≠ «нова»
        for i, w in enumerate(words[:3]):
            one = re.sub(r"\W", "", w.lower())
            two = one + re.sub(r"\W", "", words[i + 1].lower()) if i + 1 < len(words) else ""      # «но ва» → «нова»
            for s, used in ((one, 1), (two, 2)):
                if s and any(close(s, n) for n in names if n):
                    return " ".join(words[i + used:]).lstrip(" ,.!?-—:"), True
        return text, False

    @staticmethod
    def chime():
        try:
            import winsound; winsound.Beep(1320, 70); winsound.Beep(1760, 70)
        except Exception: pass

    def wake_loop(self):
        """Фоновое прослушивание одним открытым потоком: фон шума — скользящий минимум, фразы режутся по паузам и
        распознаются в отдельном потоке. Так не теряется начало фразы и ничего не нужно нажимать."""
        while True:
            try:
                if not self.mem.cfg["wake"]: time.sleep(0.3); continue
                self.wake_stream()
            except Exception as e:
                if time.time() - self._werr > 60: self._werr = time.time(); self.ui(self.put, f"Микрофон недоступен: {e}\n\n", "time")
                time.sleep(4)

    def wake_stream(self):
        rate, block = 16000, 800
        pre, frames, floor = deque(maxlen=8), [], deque(maxlen=80)
        started, silent, voiced = False, 0, 0
        if self.state_ == "idle": self.set_state("waiting")
        cur_mic = self.mem.cfg.get("mic")
        with sd.InputStream(samplerate=rate, channels=1, dtype="int16", blocksize=block, device=self.mic_index()) as st:
            while self.mem.cfg["wake"]:
                if self.mem.cfg.get("mic") != cur_mic: break          # микрофон сменили в настройках: поток откроется заново
                data, _ = st.read(block); x = data[:, 0].copy(); c = self.mem.cfg
                rms = float(np.sqrt(np.mean(x.astype(np.float32) ** 2)))
                if self.is_busy() or self.hold or self.state_ == "speaking" or time.time() - self.last_end < 0.8:
                    pre.clear(); frames, started, silent, voiced = [], False, 0, 0; continue       # пока Нова говорит или думает — не слушаем
                self.level = min(rms / 3000, 1)
                if not started: floor.append(rms)
                thr = max((float(np.percentile(floor, 25)) if len(floor) > 8 else rms) * c["mic_sens"], 300)
                if rms > thr:
                    if not started: frames, started = list(pre), True
                    silent, voiced = 0, voiced + 1
                elif started: silent += 1
                (frames if started else pre).append(x)
                need = max(4, int(c["silence"] * rate / block))
                if started and (silent > need or len(frames) * block / rate > c["max_rec"]):
                    if voiced >= 3:
                        audio = sr.AudioData(np.concatenate(frames).tobytes(), rate, 2)
                        threading.Thread(target=self.pipeline, kwargs=dict(wake=True, audio=audio), daemon=True).start()
                    frames, started, silent, voiced = [], False, 0, 0; pre.clear()

    def mic_index(self):
        name = self.mem.cfg.get("mic")
        if not name or name == MIC_DEFAULT: return None
        try:
            for i, d in enumerate(sd.query_devices()):
                if d["max_input_channels"] > 0 and d["name"] == name: return i
        except Exception: pass
        return None

    def record(self, wait=None):
        c = self.mem.cfg; rate, block = 16000, 800
        wait = wait or c["wait_speech"]
        need_sil = max(4, int(c["silence"] * rate / block))
        pre, frames, noise = deque(maxlen=6), [], []
        started, silent, thr, t0 = False, 0, 400.0, time.time()
        self.stop_rec.clear()
        with sd.InputStream(samplerate=rate, channels=1, dtype="int16", blocksize=block, device=self.mic_index()) as st:
            while not self.stop_rec.is_set():
                data, _ = st.read(block); x = data[:, 0].copy()
                rms = float(np.sqrt(np.mean(x.astype(np.float32) ** 2))); self.level = min(rms / 3000, 1)
                if len(noise) < 6: noise.append(rms); thr = max(np.mean(noise) * c["mic_sens"], 350); continue
                if rms > thr:
                    if not started: frames = list(pre)
                    started, silent = True, 0
                elif started: silent += 1
                (frames if started else pre).append(x)
                if started and silent > need_sil: break
                if not started and time.time() - t0 > wait: frames = []; break
                if time.time() - t0 > c["max_rec"]: break
        self.level = 0
        if self.stop_rec.is_set() or not frames: return None
        return sr.AudioData(np.concatenate(frames).tobytes(), rate, 2)

    def pipeline(self, text=None, att=None, wake=False, audio=None):
        if not self.take(): return                # атомарная проверка: две фразы подряд больше не запускают два конвейера
        voice = text is None; failed = False; c = self.mem.cfg
        self.silent = not voice and not c["speak_typed"]
        try:
            if voice:
                if audio is None:
                    self.set_state("waiting" if wake and time.time() >= self.conv_until else "listening")
                    audio = self.record(wait=4 if wake else None)
                    if audio is None: return
                self.set_state("thinking")
                try: text = self.recognize(audio, c["lang"])
                except sr.UnknownValueError:
                    if not wake: self.say("Не расслышала, повтори, пожалуйста.")
                    return
                except sr.RequestError:
                    if wake: time.sleep(3)
                    else: self.say("Нет связи с сервисом распознавания речи.")
                    return
                if wake:
                    text, hit = self.strip_name(text)
                    if not hit and time.time() >= self.conv_until: return          # это не мне — молчим
                    if hit and c["wake_chime"]: self.chime()
                    if not text.strip():
                        self.ui(self.user_msg, c["name"] + "?"); self.say("Слушаю."); return
            self.ui(self.user_msg, text, att); self.mem.request(text); self.set_state("thinking")
            has_att = bool(att and (att["img"] or att["file"]))
            res = self.ask_ai(text, att=att) if has_att else self.route(text)
            if isinstance(res, tuple): self.say(*res)
            elif res: self.say(res)
        except Exception as e:
            failed = True; log_err("pipeline", e)
            if not wake or time.time() - self._werr > 60:
                self._werr = time.time(); self.ui(self.put, f"Ошибка: {e}\n\n", "time")
            if wake: time.sleep(3)
        finally:
            self.release(); self.silent = False
            self.set_state("waiting" if c["wake"] else "idle")
            if voice and not failed and (wake or c["auto"]) and c["conv_window"] > 0 and self.last_end >= time.time() - 5:
                self.conv_until = time.time() + c["conv_window"]       # после ответа можно продолжать без имени
            if voice and not wake and not failed and c["auto"] and not self.stop_rec.is_set():
                self.ui(self.after, 300, self.start_voice)

    # ---------- команды ----------
    def tweak(self, key, delta, lo, hi, msg):
        self.cfg_set(key, max(lo, min(hi, int(self.mem.cfg[key]) + delta))); return msg

    def route(self, raw):
        if UI_LANG == "en":
            raw = en_to_ru(raw)
            if raw == "__help__": return EN_HELP
        n = re.escape(self.mem.cfg["name"].lower())
        t = re.sub(rf"^({n}|эй {n}|слушай)[, ]+", "", raw.lower().strip(" .!?,"))
        d = self.mem.d
        if m := re.match(r"меня зовут\s+(\w+)", t):
            self.mem.fact("Зовут " + m[1].title()); return f"Приятно познакомиться, {m[1].title()}! Запомнила."
        if m := re.match(r"запомни,?\s*(?:что\s+)?(.+)", t): self.mem.fact(m[1]); return "Запомнила."
        if re.match(r"забудь\s+(всё|все|обо мне)", t):
            d["facts"], d["requests"], d["history"] = [], [], []; self.mem.save(); return "Всё стёрла. Начинаем с чистого листа."
        if m := re.match(r"забудь\s+(.+)", t):
            d["facts"] = [f for f in d["facts"] if m[1] not in f.lower()]; self.mem.save(); return "Готово, забыла."
        if re.search(r"что ты (обо мне )?(знаешь|помнишь)", t):
            return ("Вот что я о тебе знаю.", "\n".join("- " + f for f in d["facts"])) if d["facts"] else \
                "Пока почти ничего. Расскажи о себе или скажи «запомни, что…»."
        if re.search(r"что я (просил|спрашивал)", t):
            r = d["requests"][-6:-1]
            return ("Вот твои последние запросы.", "\n".join("- " + x for x in r)) if r else "Пока это твой первый запрос."
        # быстрые настройки голосом
        if re.search(r"говори быстрее|быстрее говори", t): return self.tweak("rate", 10, -50, 80, "Говорю быстрее.")
        if re.search(r"говори медленнее|медленнее говори", t): return self.tweak("rate", -10, -50, 80, "Говорю медленнее.")
        if re.fullmatch(r"(сделай )?громче", t): return self.tweak("volume", 15, 0, 100, "Громче.")
        if re.fullmatch(r"(сделай )?тише", t): return self.tweak("volume", -15, 0, 100, "Тише.")
        if re.search(r"(выключи|отключи) озвучку", t): self.cfg_set("tts", False); return "Озвучка выключена, отвечаю текстом."
        if re.search(r"включи озвучку", t): self.cfg_set("tts", True); return "Озвучка включена."
        if re.search(r"настройки\s+нов", t): self.ui(self.open_settings); return "Открываю настройки."
        if (r := self.plugin_route(t, raw)) is not None: return r
        for handler in (self.extra_music, self.extra, self.extra2, self.extra3):      # таймеры/медиа/обновления → файлы/зрение → мышь/столы/система
            if (r := handler(t, raw)) is not None: return r         # (extra идёт первым: иначе «останови музыку» ловило «закрой программу»)
        if re.search(r"диагностик|проверь (пк|комп)|состояни. (пк|комп)|характеристик|тормозит", t): return self.diag()
        if m := re.match(r"(включи|поставь|запусти)\s+(музык\w*|песн\w*|трек)\s*(.*)", t):
            q = m[3] or "музыка для работы"
            webbrowser.open("https://www.youtube.com/results?search_query=" + quote(q)); return f"Включаю: {q}."
        if m := re.match(r"(найди|загугли|поищи)\s+(.+)", t):
            webbrowser.open("https://www.google.com/search?q=" + quote(m[2])); return f"Ищу: {m[2]}."
        if m := re.match(r"(открой|запусти|включи|зайди на)\s+(.+)", t):
            return self.open_any(re.sub(r"^(сайт|приложение|программу|программа)\s+", "", m[2]).strip())
        if re.search(r"который час|сколько (сейчас )?времени|скажи время", t): return time.strftime("Сейчас %H:%M.")
        if re.search(r"какое (сегодня )?число|какая (сегодня )?дата|какой (сегодня )?день", t):
            n_ = time.localtime(); return f"Сегодня {DAYS[n_.tm_wday]}, {n_.tm_mday} {MONTHS[n_.tm_mon - 1]}."
        if re.search(r"что ты умеешь|^помощь$", t):
            return ("Я проверяю компьютер, открываю сайты и программы, ищу в Google, включаю музыку, помню тебя и отвечаю как ИИ.",
                    "- **Диагностика:** «проверь компьютер»\n- **Программы и сайты:** «открой дискорд», «открой ютуб»\n"
                    "- **Поиск и музыка:** «найди …», «включи музыку …»\n- **Память:** «запомни, что …», «что ты обо мне знаешь», «забудь всё»\n"
                    "- **Голос:** «говори быстрее/медленнее», «громче/тише», «выключи озвучку», «настройки нова»\n"
                    "- **Таймеры:** «таймер на 5 минут», «напомни через час позвонить»\n"
                    "- **Заметки:** «запиши заметку …», «покажи заметки»\n"
                    "- **Полезное:** «посчитай 25 умножить на 4», «погода в Москве», «курс доллара», «брось кубик», «сделай скриншот»\n"
                    "- **Буфер и выделение:** «прочитай буфер», «объясни выделенное», «скопируй код», «сохрани чат»\n"
                    "- **Музыка на ПК:** «пауза», «следующий трек», «компьютер громче»\n"
                    "- **Обновления:** «проверь обновления», «обнови себя», «какая у тебя версия»\n"
                    "- **Всё остальное:** спроси как у ИИ")
        return self.ask_ai(raw)

    def open_any(self, n):
        if n in SITES or re.match(r"^[\w-]+\.[a-z]{2,}", n):
            webbrowser.open("https://" + SITES.get(n, n.replace(" ", ""))); return f"Открываю {n}."
        if os.name != "nt": return "Запуск программ пока работает только в Windows."
        if n in SYSTEM_ARGS: os.startfile(SYSTEM_ARGS[n]); return f"Открываю {n}."
        key = ALIASES.get(n, n); apps = dict(self.apps)
        hit = next((k for k in apps if k == key), None) or next((k for k in apps if key in k), None) \
            or next(iter(difflib.get_close_matches(key, apps, 1, 0.6)), None)
        if hit: os.startfile(apps[hit]); return f"Запускаю {hit.title()}."
        return f"Не нашла программу «{n}». Могу поискать в Google — скажи «найди {n}»."

    # ---------- ИИ: потоковый ответ, озвучка начинается с первого предложения ----------
    def post_ai(self, msgs, stream=False):
        c = self.mem.cfg
        hdr = {"User-Agent": f"Nova/{VERSION}"}
        key = str(c.get("ai_key", "")).strip()
        if key: hdr["Authorization"] = "Bearer " + key
        url = str(c.get("ai_url", "")).strip() or AI_URL
        r = requests.post(url, json={"model": c["ai_model"], "messages": msgs, "stream": stream},
                          headers=hdr, timeout=(8, c["ai_timeout"]), stream=stream)
        if r.status_code >= 400:
            try: body = r.text[:300]
            except Exception: body = ""
            raise AIError(r.status_code, body)
        return r

    def emit_ai(self, full, pos, final):
        m = DETAILS_RE.search(full)
        chunk = (full[:m.start()] if m else full)[pos:]
        if final or m: k = len(chunk)
        else:
            ends = [x.end() for x in re.finditer(r"[.!?…]\s|\n", chunk)]
            if not ends: return pos
            k = ends[-1]
        for s in split_long(sentences(chunk[:k])): self.speaker.feed(s)
        return pos + k

    def user_content(self, text, att):
        """(текст для истории, содержимое сообщения для ИИ): файлы вставляются текстом, фото — как картинки."""
        c, att = self.mem.cfg, att or {"img": [], "file": []}
        notes = []
        for p in att["file"]:
            body = read_file_text(p)
            notes.append(f"[Файл «{Path(p).name}»]\n{body}" if body is not None else
                         f"[Файл «{Path(p).name}» приложен, но его содержимое прочитать нельзя; путь: {p}]")
        full = text + ("\n\n" + "\n\n".join(notes)[:60000] if notes else "")
        names = [Path(p).name for p in att["img"] + att["file"]]
        hist = text + (f" [вложения: {', '.join(names)}]" if names else "")
        if not att["img"]: return hist, full, 0
        if not c["vision"]: return hist, full + "\n\n(Фото приложены, но зрение выключено в настройках.)", 0
        parts = [{"type": "text", "text": full}]
        for p in att["img"]:
            u = img_b64(p, int(c["img_side"]))
            if u: parts.append({"type": "image_url", "image_url": {"url": u}})
        return hist, parts, len(parts) - 1

    def ask_ai(self, text, learn=True, att=None):
        d, c = self.mem.d, self.mem.cfg
        self.ai_ok = True
        if not c["ai"]: self.ai_ok = False; return "ИИ отключён в настройках."
        hist, content, n_img = self.user_content(text, att)
        h = d["history"]; h.append({"role": "user", "content": hist})
        sysm = (f"Ты {c['name']}. {PERSONAS.get(c['persona'], PERSONAS['Дружелюбная'])} {'Answer in English.' if UI_LANG == 'en' else 'Говоришь по-русски.'} Сначала дай устный ответ "
                f"({STYLES.get(c['ai_style'], STYLES['Коротко'])}, без markdown и эмодзи). Если нужны списки, шаги, код или подробности — "
                "после ответа поставь отдельную строку --- и оформи подробности в markdown (**жирный**, - списки, `код`, блоки ```). "
                "Эта часть не озвучивается. Сейчас " + time.strftime("%d.%m.%Y %H:%M") + ".")
        if d["facts"]: sysm += " Известные факты о пользователе: " + "; ".join(d["facts"]) + "."
        if len(d["requests"]) > 1: sysm += " Его недавние запросы: " + "; ".join(d["requests"][-8:-1]) + "."
        msgs = [{"role": "system", "content": sysm}] + h[-int(c["history_len"]):-1] + [{"role": "user", "content": content}]
        sp, full, pos = self.speaker, "", 0
        sp.begin()
        try:
            try:
                r = self.post_ai(msgs, True); r.raise_for_status(); r.encoding = "utf-8"
                for line in r.iter_lines(chunk_size=None, decode_unicode=True):
                    if isinstance(line, bytes): line = line.decode("utf-8", "ignore")
                    if not line or not line.startswith("data:"): continue
                    p = line[5:].strip()
                    if p == "[DONE]": break
                    try: full += json.loads(p)["choices"][0]["delta"].get("content") or ""
                    except Exception: continue
                    pos = self.emit_ai(full, pos, False)
            except Exception as ex:
                if isinstance(ex, AIError) and ex.status in (401, 402, 403, 404, 429): raise
                if not full.strip():                              # стрим не получился — обычный запрос
                    full = self.post_ai(msgs).json()["choices"][0]["message"]["content"]
            full = full.strip()
            if not full: raise RuntimeError("пустой ответ")
            self.emit_ai(full, pos, True)
            m = DETAILS_RE.search(full)
            card = full[m.end():].strip(" -\n") if m else None
        except Exception as ex:
            self.ai_ok = False; h.pop(); sp.end(); log_err("ai", ex)
            if n_img: return "Не получилось отправить фото ИИ — возможно, выбранная модель не умеет смотреть картинки или нет связи."
            return ai_error_text(ex)
        h.append({"role": "assistant", "content": full}); d["history"] = h[-30:]; self.mem.save()
        self.last_ai = full
        if c["learn"] and learn: threading.Thread(target=self.learn, args=(text,), daemon=True).start()
        sp.end(card or None)
        return ""          # "" = «ответ уже озвучен»; None означало бы «команда не распознана» и вызвало бы второй запрос к ИИ

    def learn(self, text):
        if len(text) < 12 or not re.search(r"\b(я|меня|мой|моя|моё|мое|мои|мне|люблю|работаю|живу|учусь)\b", text.lower()): return
        try:
            p = ("Выдели из сообщения только устойчивые факты о пользователе (имя, возраст, город, работа, увлечения, проекты, "
                 "предпочтения). Ответь только JSON-массивом коротких фраз на русском, например [\"Увлекается Unity\"]. "
                 "Если фактов нет — []. Сообщение: " + text)
            r = self.post_ai([{"role": "user", "content": p}])
            arr = json.loads(re.search(r"\[.*\]", r.json()["choices"][0]["message"]["content"], re.S)[0])
            for f in arr[:4]:
                if isinstance(f, str): self.mem.fact(f)
        except Exception: pass

    # ---------- диагностика ----------
    def diag(self):
        cpu = psutil.cpu_percent(interval=0.5); vm = psutil.virtual_memory(); disk = psutil.disk_usage(os.path.abspath(os.sep))
        if self._gpu is None:
            self._gpu = ""
            if os.name == "nt":
                try:
                    self._gpu = subprocess.check_output(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_VideoController).Name"],
                                                        text=True, creationflags=0x08000000, timeout=8).strip().replace("\n", ", ")
                except Exception: pass
        agg = {}
        for p in psutil.process_iter(["name", "memory_info"]):
            mi = p.info["memory_info"]
            if mi: agg[p.info["name"] or "?"] = agg.get(p.info["name"] or "?", 0) + mi.rss
        top = [(n, v / 1e9) for n, v in sorted(agg.items(), key=lambda x: -x[1])[:3]]
        bat = psutil.sensors_battery(); up = (time.time() - psutil.boot_time()) / 3600
        L = [f"**Процессор:** {psutil.cpu_count(logical=False)} ядер / {psutil.cpu_count()} потоков, загрузка {cpu:.0f}%",
             f"**Память:** {vm.used / 1e9:.1f} из {vm.total / 1e9:.1f} ГБ ({vm.percent:.0f}%)",
             f"**Диск:** свободно {disk.free / 1e9:.0f} из {disk.total / 1e9:.0f} ГБ"]
        if self._gpu: L.append("**Видеокарта:** " + self._gpu)
        if bat: L.append(f"**Батарея:** {bat.percent:.0f}%" + (" (заряжается)" if bat.power_plugged else ""))
        L.append(f"**Без перезагрузки:** {up:.1f} ч")
        if top: L.append("**Больше всего памяти:** " + ", ".join(f"`{n}` {g:.1f} ГБ" for n, g in top))
        speak = f"Процессор загружен на {cpu:.0f} процентов, память занята на {vm.percent:.0f}, на диске свободно {disk.free / 1e9:.0f} гигабайт."
        if top: speak += f" Больше всего памяти ест {top[0][0].replace('.exe', '')}."
        if cpu > 85 or vm.percent > 85: speak += " Нагрузка высокая, стоит закрыть лишнее."
        return speak, "\n".join("- " + x for x in L)

    # ---------- окно настроек ----------
    def open_settings(self):
        if self.win is not None and self.win.isVisible(): self.win.raise_(); self.win.activateWindow(); return
        c = self.mem.cfg
        w = self.win = QDialog(self); w.setWindowTitle("Настройки"); w.resize(540, 800)
        w.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        w.destroyed.connect(lambda *_, w=w: setattr(self, "win", None) if self.win is w else None)
        outer = QVBoxLayout(w); outer.setContentsMargins(0, 0, 0, 0)
        sa = QScrollArea(); sa.setWidgetResizable(True); sa.setFrameShape(QFrame.Shape.NoFrame); outer.addWidget(sa)
        body = QWidget(); body.setObjectName("body"); sa.setWidget(body)
        col = QVBoxLayout(body); col.setSpacing(8); col.setContentsMargins(16, 6, 22, 18)

        def sec(t):
            l = QLabel(t); l.setStyleSheet(f"color:{CYAN};font-size:15px;font-weight:700;margin-top:14px;"); col.addWidget(l)

        def line(label, widget, stretch=False):
            row = QHBoxLayout(); lb = QLabel(label); lb.setWordWrap(True); row.addWidget(lb, 1); row.addWidget(widget, 1 if stretch else 0); col.addLayout(row)

        def slider(label, key, lo, hi, fmt="{:.0f}", scale=1):
            s = QSlider(Qt.Orientation.Horizontal); s.setRange(int(lo * scale), int(hi * scale)); s.setValue(int(round(c[key] * scale))); s.setFixedWidth(170)
            val = QLabel(fmt.format(c[key])); val.setFixedWidth(46); val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

            def cb(v):
                x = round(v / scale, 1) if scale != 1 else v
                self.cfg_set(key, x); val.setText(fmt.format(x))
            s.valueChanged.connect(cb)
            row = QHBoxLayout(); lb = QLabel(label); lb.setWordWrap(True); row.addWidget(lb, 1); row.addWidget(s); row.addWidget(val); col.addLayout(row)

        def switch(label, key, color=VIO, slot=None):
            t = Toggle(color); t.setChecked(bool(c[key])); t.toggled.connect(slot or (lambda v: self.cfg_set(key, bool(v))))
            row = QHBoxLayout(); row.addWidget(t); lb = QLabel(label); lb.setWordWrap(True); row.addWidget(lb, 1); col.addLayout(row)

        def menu(label, key, values, show=lambda v: v, store=lambda v: v):
            m = QComboBox(); m.addItems(values); m.setCurrentText(show(c[key])); m.setFixedWidth(230)
            m.currentTextChanged.connect(lambda v: self.cfg_set(key, store(v))); line(label, m)

        def entry(label, key):
            e = QLineEdit(str(c[key])); e.setFixedWidth(230); e.setStyleSheet("min-height:30px;border-radius:15px;")
            e.editingFinished.connect(lambda: self.cfg_set(key, e.text().strip() or DEFAULT_CFG[key])); line(label, e); return e

        def folder(label, key):
            e = entry(label, key)

            def pick():
                p = QFileDialog.getExistingDirectory(w, label, c[key] if os.path.isdir(c[key]) else "")
                if p: p = os.path.normpath(p); e.setText(p); self.cfg_set(key, p)
            b = QPushButton("Выбрать папку…"); b.setStyleSheet("min-height:28px;"); b.clicked.connect(pick); col.addWidget(b, 0, Qt.AlignmentFlag.AlignRight)

        def btn(text, fn):
            b = QPushButton(text); b.clicked.connect(lambda _=False: fn()); col.addWidget(b)

        sec("Озвучка")
        switch("Озвучивать ответы", "tts")
        switch("Текст появляется синхронно со словами", "sync_text")
        slider("Темп, %", "rate", -50, 80)
        slider("Тон, Гц", "pitch", -40, 40)
        slider("Громкость, %", "volume", 0, 100)
        btn("Проверить голос", lambda: threading.Thread(target=self.test_voice, daemon=True).start())

        sec("Микрофон и распознавание")
        mics = mic_names()
        menu("Микрофон", "mic", mics, show=lambda v: v if v in mics else MIC_DEFAULT)
        menu("Язык речи", "lang", list(LANGS), show=lambda v: next((k for k, x in LANGS.items() if x == v), "Русский"), store=LANGS.get)
        slider("Чувствительность (меньше = чувствительнее)", "mic_sens", 1.5, 5, "{:.1f}", 10)
        slider("Пауза до конца фразы, с", "silence", 0.4, 2.0, "{:.1f}", 10)
        slider("Ждать начала речи, с", "wait_speech", 3, 20)
        slider("Макс. длина записи, с", "max_rec", 5, 60)

        sec("ИИ")
        switch("Отвечать через ИИ", "ai")
        switch("Запоминать факты обо мне автоматически", "learn")
        menu("Длина ответа", "ai_style", list(STYLES))
        menu("Характер помощника", "persona", list(PERSONAS))
        def pick_provider(name):
            u, m, _ = AI_PROVIDERS[name]
            e_url.setText(u); e_model.setText(m); e_key.setText("")
            self.cfg_set("ai_url", u); self.cfg_set("ai_model", m); self.cfg_set("ai_key", "")
            self.flash("Вставь ключ для " + name, 4000)
        menu_w = QComboBox(); menu_w.addItems(list(AI_PROVIDERS)); menu_w.setFixedWidth(230)
        menu_w.setCurrentText(next((k for k, v in AI_PROVIDERS.items() if (c.get("ai_url") or AI_URL) == v[0]), "Groq"))
        menu_w.textActivated.connect(pick_provider)
        line("Сервис ИИ (сам подставит адрес и модель)", menu_w)
        e_model = entry("Модель", "ai_model")
        e_key = entry("API-ключ ИИ", "ai_key")
        e_url = entry("Адрес ИИ (пусто = по умолчанию)", "ai_url")
        btn("Получить бесплатный ключ для этого сервиса", lambda: webbrowser.open(AI_PROVIDERS[menu_w.currentText()][2]))
        btn("Проверить ИИ", lambda: threading.Thread(target=self.test_ai, daemon=True).start())
        btn("Скачать модель для Ollama (на этом компьютере)", lambda: threading.Thread(target=self.pull_model, daemon=True).start())
        slider("Сообщений в контексте", "history_len", 2, 30)
        slider("Таймаут ответа, с", "ai_timeout", 10, 120)

        sec("Интерфейс")
        entry("Имя помощника", "name")
        m_l = QComboBox(); m_l.addItems(["Русский", "English"]); m_l.setFixedWidth(230)
        m_l.setCurrentText("English" if c.get("ui_lang") == "en" else "Русский")
        m_l.currentTextChanged.connect(lambda v: (self.cfg_set("ui_lang", "en" if v == "English" else "ru"),
                                                  self.flash("Перезапусти Нову, чтобы сменить язык / Restart Nova to switch language", 6000)))
        line("Язык интерфейса / Interface language", m_l)
        entry("Город для погоды", "city")
        menu("Цвет шара", "theme", list(THEMES))
        menu("Вид шара (скин)", "skin", ["Волны", "Кольцо", "Ядро", "Орбита", "Спектр"])
        menu("Тема окна (после перезапуска)", "ui_theme", list(UI_PALETTES))
        btn("Перезапустить Нову", self.restart_app)
        switch("Автокопирование выделенного текста", "copy_on_select")
        switch("Закрытие окна сворачивает в трей", "tray_close")
        switch("Глобальная горячая клавиша для голоса", "hotkey_on")
        entry("Сочетание клавиш (после перезапуска)", "hotkey")
        slider("Размер шрифта", "font_size", 9, 18)
        slider("Прозрачность окна, %", "opacity", 50, 100)
        switch("Поверх всех окон", "topmost")

        sec("Отклик на имя и диалог")
        switch("Отзываться на своё имя (микрофон слушает всегда)", "wake", CYAN, lambda v: self.wake_t.setChecked(bool(v)))
        entry("Другие варианты имени (через запятую)", "wake_aliases")
        slider("Продолжать без имени после ответа, с (0 — выкл)", "conv_window", 0, 120)
        switch("Короткий сигнал, когда услышала своё имя", "wake_chime")
        switch("Озвучивать ответы на напечатанное", "speak_typed")
        note = QLabel("Распознавание речи идёт через сервис Google, поэтому при включённом отклике на имя звук с микрофона "
                      "отправляется туда. Если это не нужно — выключи переключатель."); note.setWordWrap(True)
        note.setStyleSheet(f"color:{MUTE};"); col.addWidget(note)

        sec("Фото, файлы и зрение")
        switch("ИИ может смотреть фото и экран", "vision")
        slider("Размер фото для ИИ, px", "img_side", 512, 2048)

        sec("Управление компьютером")
        switch("Разрешить управление мышью и клавиатурой", "allow_control")
        switch("Разрешить закрывать программы, сон и выключение", "allow_power")
        switch("Разрешить команды терминала", "allow_shell")
        switch("Спрашивать подтверждение у опасных действий", "confirm_actions")
        folder("Папка для создаваемых файлов", "work_dir")

        sec("Автосохранение чата")
        switch("Сохранять чат автоматически", "autosave")
        switch("Показывать прошлый чат при запуске", "restore_chat")
        folder("Папка автосохранения", "autosave_dir")
        menu("Формат файла", "autosave_fmt", ["txt", "md"])
        slider("Как часто, сек", "autosave_sec", 5, 300)
        slider("Сколько файлов хранить", "autosave_keep", 1, 200)
        btn("Сохранить чат сейчас", lambda: (setattr(self, "saved_txt", ""), self.autosave(), self.flash("Чат сохранён")))
        btn("Открыть папку с чатами", lambda: (Path(c["autosave_dir"]).mkdir(parents=True, exist_ok=True), self.open_path(c["autosave_dir"])))

        sec("Обновления и запуск")
        ver = QLabel(f"Версия {VERSION} · репозиторий {REPO}" + (" · exe" if FROZEN else " · скрипт")); ver.setStyleSheet(f"color:{MUTE};"); col.addWidget(ver)
        switch("Проверять обновления автоматически", "auto_update")
        switch("Устанавливать найденные обновления без вопросов", "auto_install")
        slider("Как часто проверять, ч", "update_hours", 1, 48)
        switch("Запускать Нову вместе с Windows", "autostart")

        def check_now():
            def run():
                info, err = self.check_update()
                if err: self.ui(self.put, err + "\n\n", "time")
                elif not info: self.ui(self.put, f"У тебя последняя версия — {VERSION}.\n\n", "time")
                else: self.pending = info; self.ui(self.show_update, info)
            threading.Thread(target=run, daemon=True).start(); self.flash("Проверяю обновления…")
        btn("Проверить обновления сейчас", check_now)

        sec("Пульт на телефоне")
        switch("Включить пульт (только в домашней сети Wi-Fi)", "remote_on", VIO, lambda v: self.toggle_remote(bool(v)))
        entry("Порт пульта (после перезапуска)", "remote_port")
        btn("Показать код подключения", self.show_pair_dialog)
        note_r = QLabel("Телефон открывает страницу Новы в браузере. Выключение, перезагрузка и команды терминала с пульта недоступны. Windows может спросить разрешение для сети: выбери «Частные сети».")
        note_r.setWordWrap(True); note_r.setStyleSheet(f"color:{MUTE};"); col.addWidget(note_r)

        sec("Telegram: управление из любой точки")
        switch("Включить управление через Telegram-бота", "tg_on", VIO, lambda v: self.toggle_tg(bool(v)))
        entry("Токен бота (из @BotFather)", "tg_token")
        btn("Подключить Telegram (показать код)", self.show_tg_dialog)
        switch("Писать мне в Telegram, когда Нова запускается", "tg_hello")
        note_t = QLabel("Бесплатно и без настройки роутера: Нова сама спрашивает у Telegram, нет ли команд. Бот отвечает только привязанному владельцу.")
        note_t.setWordWrap(True); note_t.setStyleSheet(f"color:{MUTE};"); col.addWidget(note_t)

        sec("Плагины")
        pl_box = QVBoxLayout(); pl_box.setSpacing(8)

        def fill():
            while pl_box.count():
                it_ = pl_box.takeAt(0)
                if it_.widget(): it_.widget().deleteLater()
            rows_ = self.plugin_list()
            if not rows_:
                lb_ = QLabel(tr("Плагинов пока нет.")); lb_.setStyleSheet(f"color:{MUTE};"); pl_box.addWidget(lb_)
            for r_ in rows_: pl_box.addWidget(self.plugin_row(r_, fill))
        col.addWidget(PluginDrop(lambda fs_: (self.plugin_install_ui(fs_), fill()), lambda: (self.plugin_pick(), fill())))
        col.addLayout(pl_box); fill()
        btn("Инструкция для разработчиков плагинов", lambda: webbrowser.open(PLUGIN_DOCS_URL))

        sec("Pro (подписка на Boosty)")
        ok_l, txt_l = license_check(c.get("license", ""))
        st_l = QLabel(("✅ " if ok_l else "") + txt_l); st_l.setWordWrap(True); st_l.setStyleSheet(f"color:{CYAN if ok_l else MUTE};"); col.addWidget(st_l)
        e_lic = entry("Ключ Pro (из поста для подписчиков)", "license")

        def check_lic():
            k = e_lic.text().strip(); self.cfg_set("license", k); r_ = license_check(k)
            st_l.setText(("✅ " if r_[0] else "") + r_[1])
            self.plugin_load_all(); fill()
        btn("Проверить ключ", check_lic)
        btn("Оформить подписку на Boosty", lambda: webbrowser.open(BOOSTY_URL))
        note_p = QLabel("Pro открывает файловый менеджер и менеджер процессов на телефоне и в Telegram, а также больше двух телефонов. Всё остальное в Нове бесплатно.")
        note_p.setWordWrap(True); note_p.setStyleSheet(f"color:{MUTE};"); col.addWidget(note_p)

        sec("Данные")
        btn("Сохранить чат в файл…", self.save_chat)
        btn("Очистить историю диалога", lambda: (self.mem.d.update(history=[]), self.mem.save()))
        btn("Очистить кэш озвучки", Speaker.clear_cache)
        btn("Сбросить настройки", self.reset_cfg)
        tip = QLabel("Голос выбирается в главном окне. Имя применится после перезапуска."); tip.setStyleSheet(f"color:{MUTE};"); tip.setWordWrap(True)
        col.addWidget(tip); col.addStretch()
        retranslate(w)
        w.show()

    def ollama_path(self):
        p = shutil.which("ollama")
        if p: return p
        for q in (Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe",
                  Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Ollama" / "ollama.exe"):
            if q.exists(): return str(q)
        return None

    def pull_model(self):
        """Скачивает выбранную модель в Ollama (один раз). Если Ollama не стоит, открывает страницу загрузки."""
        model = str(self.mem.cfg.get("ai_model", "")).strip() or "qwen2.5:3b"
        exe = self.ollama_path()
        if not exe:
            self.ui(self.put, "Ollama не установлена. Открываю страницу загрузки: поставь её и нажми эту кнопку ещё раз.\n\n", "time")
            webbrowser.open("https://ollama.com/download"); return
        flags = 0x08000000 if os.name == "nt" else 0
        try:
            requests.get("http://localhost:11434", timeout=2)
        except Exception:
            try: subprocess.Popen([exe, "serve"], creationflags=flags | 0x00000008, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception as ex: log_err("ollama-serve", ex)
            time.sleep(4)
        self.ui(self.put, f"Скачиваю модель {model} через Ollama. Это один раз: несколько минут и 1–2 ГБ. Окно не закрывай…\n\n", "time")
        try:
            r = subprocess.run([exe, "pull", model], capture_output=True, text=True, errors="ignore", timeout=3600,
                               creationflags=flags, stdin=subprocess.DEVNULL)
            if r.returncode == 0:
                self.ui(self.put, f"Модель {model} скачана. Выбери сервис «Ollama» и нажми «Проверить ИИ».\n\n", "time")
            else:
                log_err("ollama-pull", RuntimeError(((r.stderr or "") + (r.stdout or ""))[-300:]))
                self.ui(self.put, "Не получилось скачать модель. Подробности записаны в nova.log.\n\n", "time")
        except Exception as ex:
            log_err("ollama-pull", ex)
            self.ui(self.put, "Не получилось скачать модель. Подробности записаны в nova.log.\n\n", "time")

    def test_ai(self):
        if not self.take(): return
        try:
            self.ui(self.put, "Проверяю ИИ…\n", "time")
            try:
                r = self.post_ai([{"role": "user", "content": "Ответь одним словом: привет"}])
                txt = r.json()["choices"][0]["message"]["content"].strip()
                self.ui(self.put, f"ИИ работает. Ответ: {txt[:200]}\n\n", "time")
            except Exception as ex:
                log_err("test-ai", ex)
                self.ui(self.put, ai_error_text(ex) + "\n\n", "time")
        finally:
            self.release(); self.set_state("waiting" if self.mem.cfg["wake"] else "idle")

    def reset_cfg(self):
        self.mem.cfg.update(DEFAULT_CFG); self.mem.save(); self.apply_ui(); self.vmenu.setCurrentText(DEFAULT_CFG["voice"])
        for t, k in ((self.auto_t, "auto"), (self.wake_t, "wake")):
            t.blockSignals(True); t.setChecked(bool(DEFAULT_CFG[k])); t.blockSignals(False)
        self.conv_until = 0; set_autostart(False)
        if self.win is not None: self.win.close(); self.win = None
        QTimer.singleShot(150, self.open_settings)

    def test_voice(self):
        if not self.take(): return
        try: self.say("Привет! Так я звучу с текущими настройками.")
        finally: self.release(); self.set_state("idle")


def main():
    if os.name == "nt":
        try: ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("fundreamer365.Nova")   # своя иконка в панели задач
        except Exception: pass
    app = QApplication(sys.argv); app.setStyle("Fusion"); app.setApplicationName("Nova"); app.setQuitOnLastWindowClosed(False)
    if not single_instance(wait=30 if "--restarted" in sys.argv else 0):
        QMessageBox.information(None, "Нова", "Нова уже запущена — посмотри в трее или на панели задач."); return
    threading.Thread(target=cleanup_old, daemon=True).start()
    w = App(); w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
