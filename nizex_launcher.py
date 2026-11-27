#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Nizex Minecraft Launcher
Установка:  pip install PyQt6 minecraft-launcher-lib
Запуск:     python nizex_launcher.py
"""
import urllib.request, urllib.parse, time, tempfile
import sys, os, json, uuid, hashlib, random, math, shutil, subprocess, shlex, re, secrets, copy
from pathlib import Path
from datetime import date

from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer, QRectF, QUrl
from PyQt6.QtGui import (QPainter, QColor, QLinearGradient, QRadialGradient, QFont, QFontMetrics,
                         QPainterPath, QPen, QBrush, QPixmap, QDesktopServices, QIcon)
from PyQt6.QtWidgets import (QApplication, QWidget, QFrame, QLabel, QPushButton, QVBoxLayout,
                             QHBoxLayout, QGridLayout, QComboBox, QStackedWidget, QProgressBar,
                             QListWidget, QDialog, QLineEdit, QMessageBox, QFileDialog, QCheckBox,
                             QButtonGroup, QSizeGrip, QInputDialog, QListWidgetItem, QColorDialog)
import minecraft_launcher_lib as mll

# ───────────────────────── пути и настройки ─────────────────────────
BASE = Path.home() / ".nizex"
MC_DIR = BASE / "minecraft"          # общие файлы игры (библиотеки, ассеты, версии)
INST = BASE / "instances"            # папка игры для КАЖДОЙ версии (своя mods, saves, ...)
THEMES_DIR = BASE / "themes"         # сюда можно положить свои фоны: winter.png, end.png ...
CFG_FILE = BASE / "config.json"
CLIENT_DIR = BASE / "client"         # сюда кладётся nizex-client.jar (мод с функциями как в Lunar)
CLIENT_JAR = CLIENT_DIR / "nizex-client.jar"
# Встроенный клиент: положи nizex-client-1.21.4.jar рядом с лаунчером (или в подпапку client/) —
# лаунчер сам подхватит его и будет ставить в игру при каждом запуске, ничего добавлять вручную не надо.
APP_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
# Обновления: лаунчер проверяет последний релиз в этом репозитории GitHub.
UPDATE_REPO = "akefwadfg/nizex-launcher"
APP_BUILD = 0                      # номер сборки: подставляется автоматически при сборке на GitHub
APP_VERSION = f"1.0.{APP_BUILD}"


def resource_path(name):
    """Путь к файлу, лежащему внутри собранной программы (PyInstaller) или рядом со скриптом."""
    base = Path(getattr(sys, "_MEIPASS", APP_DIR))
    return base / name
BUNDLED_DIRS = [APP_DIR, APP_DIR / "client"]

# Microsoft вход. Если Microsoft ругнётся на этот client id — зарегистрируй своё приложение
# в Azure (Personal accounts, redirect https://login.live.com/oauth20_desktop.srf) и вставь его id.
# Репозиторий GitHub (user/repo), где собирается Nizex Client. Впиши свой один раз —
# и у всех, кто пользуется лаунчером, клиент сам скачается вместе с игрой при первом запуске.
DEFAULT_CLIENT_REPO = ""

CLIENT_ID = "00000000402b5328"
REDIRECT = "https://login.live.com/oauth20_desktop.srf"

RAM_OPTIONS = [2, 4, 6, 8, 10, 12, 14, 16]
RES_OPTIONS = ["По умолчанию", "854x480", "1280x720", "1600x900", "1920x1080", "2560x1440"]

DEFAULT_CFG = {
    "theme": "end", "ram": 4, "resolution": "По умолчанию", "version": "",
    "accounts": [], "active": None, "servers": [], "server_sel": None,
    "close_on_launch": False, "jvm_args": "", "nizex_client": True, "client_repo": "", "accent": "",
}


class Cfg:
    def __init__(self):
        BASE.mkdir(parents=True, exist_ok=True)
        MC_DIR.mkdir(parents=True, exist_ok=True)
        INST.mkdir(parents=True, exist_ok=True)
        THEMES_DIR.mkdir(parents=True, exist_ok=True)
        self.d = copy.deepcopy(DEFAULT_CFG)
        if CFG_FILE.exists():
            try:
                self.d.update(json.loads(CFG_FILE.read_text("utf-8")))
            except Exception:
                pass

    def __getitem__(self, k): return self.d[k]
    def __setitem__(self, k, v): self.d[k] = v

    def save(self):
        try:
            CFG_FILE.write_text(json.dumps(self.d, ensure_ascii=False, indent=2), "utf-8")
        except Exception:
            pass


# ───────────────────────── темы ─────────────────────────
THEMES = {
    "winter": dict(name="Зима", icon="❄", acc="#4aa3ff", acc2="#8fd3ff", stars=True,
                   sky=["#050d26", "#14336b", "#4f7fc0"], cel=("#eef4ff", 0.68, 0.14, 46),
                   hills=["#b9cde8", "#eef5ff"], trunk="#4a3426",
                   leaves=["#1f4a3a", "#2d6a52", "#e8f1ff"], part=("snow", ["#ffffff", "#dbe9ff"]),
                   water=None),
    "summer": dict(name="Лето", icon="☀", acc="#f08a00", acc2="#ffc13b", stars=False,
                   sky=["#2e8be0", "#7cc8f0", "#ffe9a8"], cel=("#fff3a0", 0.2, 0.16, 56),
                   hills=["#4f9a3a", "#3a8a2c"], trunk="#6b4a2b",
                   leaves=["#2f8f2f", "#3fae3f", "#57c457"], part=("pollen", ["#fff7a8", "#ffffff"]),
                   water="#2a9fd6"),
    "autumn": dict(name="Осень", icon="🍂", acc="#e2661a", acc2="#ff9a3c", stars=False,
                   sky=["#2a1426", "#c2552a", "#ffb347"], cel=("#ffd27a", 0.3, 0.42, 60),
                   hills=["#8a3b17", "#5e2a12"], trunk="#3d2414",
                   leaves=["#c2410c", "#ea580c", "#f59e0b", "#991b1b"],
                   part=("leaf", ["#ea580c", "#f59e0b", "#c2410c"]), water=None),
    "end": dict(name="Энд", icon="🟣", acc="#8a3dff", acc2="#b56cff", stars=True,
                sky=["#07020f", "#1a0838", "#3b1470"], cel=("#e9dcff", 0.62, 0.13, 50),
                hills=[], trunk="", leaves=[], part=("end", ["#c084fc", "#a855f7", "#ffffff"]),
                water=None),
    "spring": dict(name="Весна", icon="🌸", acc="#e8579a", acc2="#ff8fc1", stars=False,
                   sky=["#ff9ec7", "#ffc9de", "#fff0f5"], cel=("#fff6d0", 0.75, 0.15, 48),
                   hills=["#7bc47f", "#5eae6a"], trunk="#5b3a29",
                   leaves=["#f9a8d4", "#f472b6", "#fbcfe8"], part=("petal", ["#f9a8d4", "#fbcfe8", "#ffffff"]),
                   water="#5bc0de"),
}


def rgba(hexcolor, a):
    c = QColor(hexcolor)
    return f"rgba({c.red()},{c.green()},{c.blue()},{a})"


THEMES_ORIG = {k: (v["acc"], v["acc2"]) for k, v in THEMES.items()}
ACCENT_PRESETS = ["#8a3dff", "#4aa3ff", "#22c55e", "#f08a00", "#ef4444", "#e8579a", "#14b8a6", "#facc15"]


def lighter(hexcolor, f=130):
    return QColor(hexcolor).lighter(f).name()


def apply_accent(hexcolor):
    """Свой цвет оформления поверх любой темы. Пустая строка — вернуть цвета темы."""
    for k, th in THEMES.items():
        if hexcolor and QColor(hexcolor).isValid():
            th["acc"], th["acc2"] = QColor(hexcolor).name(), lighter(hexcolor)
        else:
            th["acc"], th["acc2"] = THEMES_ORIG[k]


def draw_hills(p, w, h, y0, amp, color, seed, step=28):
    r = random.Random(seed)
    ph = [r.uniform(0, 6.28) for _ in range(3)]
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(color))
    x = 0
    while x < w:
        v = math.sin(x * 0.004 + ph[0]) * .5 + math.sin(x * 0.011 + ph[1]) * .3 + math.sin(x * 0.027 + ph[2]) * .2
        top = int((y0 - v * amp) // 12 * 12)
        p.drawRect(x, top, step, int(h - top))
        x += step


def draw_tree(p, x, ground, s, trunk, leaves, rng):
    th = s * 4
    p.fillRect(QRectF(x, ground - th, s, th), QColor(trunk))
    for row in range(4):
        n = 5 if row in (1, 2) else 3
        for i in range(n):
            col = QColor(rng.choice(leaves))
            p.fillRect(QRectF(x + s / 2 + (i - n / 2) * s, ground - th - (row - 1) * s, s, s), col)


def build_scene(key, w, h):
    # свой фон: ~/.nizex/themes/<key>.png|jpg
    for ext in ("png", "jpg", "jpeg", "webp"):
        f = THEMES_DIR / f"{key}.{ext}"
        if f.exists():
            img = QPixmap(str(f))
            if not img.isNull():
                img = img.scaled(w, h, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                 Qt.TransformationMode.SmoothTransformation)
                return img.copy((img.width() - w) // 2, (img.height() - h) // 2, w, h)
    th = THEMES[key]
    pm = QPixmap(w, h)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    g = QLinearGradient(0, 0, 0, h)
    n = len(th["sky"]) - 1
    for i, c in enumerate(th["sky"]):
        g.setColorAt(i / n, QColor(c))
    p.fillRect(0, 0, w, h, g)
    rng = random.Random(key)
    if th["stars"]:
        for _ in range(int(w * h / 5500)):
            s = rng.choice([2, 2, 3])
            p.fillRect(rng.randint(0, w), rng.randint(0, int(h * .7)), s, s, QColor(255, 255, 255, rng.randint(80, 230)))
    col, fx, fy, sz = th["cel"]
    cx, cy = w * fx, h * fy
    rg = QRadialGradient(cx, cy, sz * 5)
    c1, c2 = QColor(col), QColor(col)
    c1.setAlpha(120); c2.setAlpha(0)
    rg.setColorAt(0, c1); rg.setColorAt(1, c2)
    p.fillRect(0, 0, w, h, rg)
    p.fillRect(QRectF(cx - sz / 2, cy - sz / 2, sz, sz), QColor(col))

    if key == "end":
        for ix, iy, iw in ((0.12, 0.45, 0.16), (0.9, 0.5, 0.2), (0.78, 0.3, 0.08)):
            for i in range(5):
                ww = w * iw * (1 - i * .18)
                p.fillRect(QRectF(w * ix - ww / 2, h * iy + i * 14, ww, 14), QColor("#d8d79e" if i == 0 else "#7d7a52"))
        cx2, top = w * .5, h * .68
        for i in range(11):
            ww = w * .62 * (1 - i * .085)
            p.fillRect(QRectF(cx2 - ww / 2, top + i * 24, ww, 24), QColor("#e3e2a8" if i == 0 else ("#a9a671" if i < 3 else "#6b6845")))
        for px, ph_ in ((.3, 150), (.42, 230), (.58, 180), (.7, 260)):
            x = w * px
            p.fillRect(QRectF(x, top - ph_, 26, ph_), QColor("#1a1028"))
            p.fillRect(QRectF(x + 6, top - ph_ - 26, 14, 26), QColor("#d946ef"))
            rg2 = QRadialGradient(x + 13, top - ph_ - 13, 60)
            rg2.setColorAt(0, QColor(217, 70, 239, 130)); rg2.setColorAt(1, QColor(217, 70, 239, 0))
            p.fillRect(QRectF(x - 50, top - ph_ - 80, 130, 130), rg2)
    else:
        ground = h * .74
        draw_hills(p, w, h, ground - 60, 50, th["hills"][0], 1)
        for _ in range(max(6, w // 130)):
            draw_tree(p, rng.randint(0, w), ground + rng.randint(-5, 30), rng.choice([10, 12, 14, 16]),
                      th["trunk"], th["leaves"], rng)
        draw_hills(p, w, h, ground + 20, 40, th["hills"][1], 2)
        if th["water"]:
            p.fillRect(0, int(h * .9), w, h, QColor(th["water"]))
            for _ in range(40):
                p.fillRect(rng.randint(0, w), rng.randint(int(h * .9), h), 30, 3, QColor(255, 255, 255, 70))
    p.end()
    return pm


# ───────────────────────── аккаунты ─────────────────────────
def offline_uuid(name):
    h = bytearray(hashlib.md5(("OfflinePlayer:" + name).encode()).digest())
    h[6] = (h[6] & 0x0f) | 0x30
    h[8] = (h[8] & 0x3f) | 0x80
    return str(uuid.UUID(bytes=bytes(h)))


def hash_pw(pw, salt):
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 120000).hex()


class TaskWorker(QThread):
    status = pyqtSignal(str)
    prog = pyqtSignal(int, int)
    ok = pyqtSignal(object)
    err = pyqtSignal(str)

    def __init__(self, fn):
        super().__init__()
        self.fn = fn
        self._max = 0

    def run(self):
        def set_max(v): self._max = v
        cb = {"setStatus": lambda s: self.status.emit(str(s)),
              "setProgress": lambda v: self.prog.emit(int(v), int(self._max)),
              "setMax": set_max}
        try:
            self.ok.emit(self.fn(cb))
        except Exception as e:
            self.err.emit(str(e) or e.__class__.__name__)


class UpdateChecker(QThread):
    found = pyqtSignal(int, str, str)   # номер сборки, ссылка на установщик, заметки
    uptodate = pyqtSignal()
    failed = pyqtSignal(str)

    def run(self):
        try:
            req = urllib.request.Request(
                f"https://api.github.com/repos/{UPDATE_REPO}/releases/latest",
                headers={"User-Agent": "NizexLauncher", "Accept": "application/vnd.github+json"})
            data = json.load(urllib.request.urlopen(req, timeout=15))
            m = re.search(r"(\d+)", str(data.get("tag_name", "")))
            build = int(m.group(1)) if m else 0
            url = next((a["browser_download_url"] for a in data.get("assets", [])
                        if a.get("name", "").lower() == "nizexlaunchersetup.exe"), "")
            if build > APP_BUILD and url:
                self.found.emit(build, url, data.get("body") or "")
            else:
                self.uptodate.emit()
        except Exception as e:
            self.failed.emit(str(e) or e.__class__.__name__)


class UpdateDownloader(QThread):
    prog = pyqtSignal(int, int)
    done = pyqtSignal(str)
    failed = pyqtSignal(str)

    def __init__(self, url):
        super().__init__()
        self.url = url

    def run(self):
        try:
            dest = Path(tempfile.gettempdir()) / "NizexLauncherSetup.exe"
            req = urllib.request.Request(self.url, headers={"User-Agent": "NizexLauncher"})
            with urllib.request.urlopen(req, timeout=30) as r, open(dest, "wb") as f:
                total = int(r.headers.get("Content-Length") or 0)
                got = 0
                while True:
                    chunk = r.read(262144)
                    if not chunk:
                        break
                    f.write(chunk)
                    got += len(chunk)
                    self.prog.emit(got, total)
            self.done.emit(str(dest))
        except Exception as e:
            self.failed.emit(str(e) or e.__class__.__name__)


class MsDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Вход через Microsoft")
        self.resize(520, 300)
        self.acc = None
        lay = QVBoxLayout(self)
        info = QLabel("1. Нажми «Открыть браузер» и войди в свой аккаунт Microsoft.\n"
                      "2. После входа откроется пустая страница — скопируй её адрес\n"
                      "    из адресной строки (начинается с https://login.live.com/...code=...)\n"
                      "3. Вставь адрес сюда и нажми «Войти».")
        lay.addWidget(info)
        b = QPushButton("Открыть браузер")
        b.clicked.connect(self.open_browser)
        lay.addWidget(b)
        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("Вставь адрес страницы после входа")
        lay.addWidget(self.url_edit)
        self.msg = QLabel("")
        self.msg.setWordWrap(True)
        lay.addWidget(self.msg)
        self.go = QPushButton("Войти")
        self.go.clicked.connect(self.login)
        lay.addWidget(self.go)
        try:
            self.url, self.state, self.verifier = mll.microsoft_account.get_secure_login_data(CLIENT_ID, REDIRECT)
        except Exception as e:
            self.url = self.state = self.verifier = None
            self.msg.setText(f"Ошибка: {e}")

    def open_browser(self):
        if self.url:
            QDesktopServices.openUrl(QUrl(self.url))

    def login(self):
        try:
            code = mll.microsoft_account.parse_auth_code_url(self.url_edit.text().strip(), self.state)
        except Exception as e:
            self.msg.setText(f"Неверный адрес: {e}")
            return
        self.go.setEnabled(False)
        self.msg.setText("Входим...")

        def job(cb):
            return mll.microsoft_account.complete_login(CLIENT_ID, None, REDIRECT, code, self.verifier)
        self.w = TaskWorker(job)
        self.w.ok.connect(self.done_ok)
        self.w.err.connect(self.done_err)
        self.w.start()

    def done_ok(self, r):
        self.acc = {"id": secrets.token_hex(8), "type": "microsoft", "name": r["name"],
                    "uuid": r["id"], "refresh": r["refresh_token"]}
        self.accept()

    def done_err(self, e):
        self.go.setEnabled(True)
        self.msg.setText(f"Не удалось войти: {e}")


class LocalDialog(QDialog):
    def __init__(self, parent, cfg):
        super().__init__(parent)
        self.cfg = cfg
        self.acc = None
        self.setWindowTitle("Логин и пароль")
        self.resize(380, 240)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Логин (ник в игре, 3–16 символов: латиница, цифры, _)"))
        self.login = QLineEdit()
        lay.addWidget(self.login)
        lay.addWidget(QLabel("Пароль (от 4 символов)"))
        self.pw = QLineEdit()
        self.pw.setEchoMode(QLineEdit.EchoMode.Password)
        lay.addWidget(self.pw)
        self.msg = QLabel("Нового логина ещё нет — он создастся. Существующий — войдёт.")
        self.msg.setWordWrap(True)
        lay.addWidget(self.msg)
        b = QPushButton("Войти / создать")
        b.clicked.connect(self.submit)
        lay.addWidget(b)

    def submit(self):
        name, pw = self.login.text().strip(), self.pw.text()
        if not re.fullmatch(r"[A-Za-z0-9_]{3,16}", name):
            self.msg.setText("Логин: 3–16 символов, латиница, цифры и _")
            return
        if len(pw) < 4:
            self.msg.setText("Пароль слишком короткий")
            return
        ex = next((a for a in self.cfg["accounts"] if a["type"] == "local" and a["name"].lower() == name.lower()), None)
        if ex:
            if hash_pw(pw, ex["salt"]) != ex["pw"]:
                self.msg.setText("Неверный пароль")
                return
            self.acc = ex
        else:
            salt = secrets.token_hex(16)
            self.acc = {"id": secrets.token_hex(8), "type": "local", "name": name,
                        "uuid": offline_uuid(name), "salt": salt, "pw": hash_pw(pw, salt)}
        self.accept()


class AccountsDialog(QDialog):
    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.setWindowTitle("Аккаунты")
        self.resize(480, 420)
        lay = QVBoxLayout(self)
        self.list = QListWidget()
        lay.addWidget(self.list)
        r1 = QHBoxLayout()
        for text, fn in (("Выбрать", self.choose), ("Удалить", self.delete)):
            b = QPushButton(text); b.clicked.connect(fn); r1.addWidget(b)
        lay.addLayout(r1)
        r2 = QHBoxLayout()
        for text, fn in (("+ Microsoft", self.add_ms), ("+ Логин и пароль", self.add_local)):
            b = QPushButton(text); b.clicked.connect(fn); r2.addWidget(b)
        lay.addLayout(r2)
        self.fill()

    def fill(self):
        self.list.clear()
        for a in self.win.cfg["accounts"]:
            mark = "✓ " if a["id"] == self.win.cfg["active"] else ""
            kind = "Microsoft" if a["type"] == "microsoft" else "Логин/пароль"
            it = QListWidgetItem(f"{mark}{a['name']}   ·   {kind}")
            it.setData(Qt.ItemDataRole.UserRole, a["id"])
            self.list.addItem(it)

    def selected(self):
        it = self.list.currentItem()
        if not it:
            return None
        i = it.data(Qt.ItemDataRole.UserRole)
        return next((a for a in self.win.cfg["accounts"] if a["id"] == i), None)

    def set_active(self, acc):
        self.win.cfg["active"] = acc["id"]
        self.win.cfg.save()
        self.win.refresh_account()
        self.fill()

    def choose(self):
        a = self.selected()
        if not a:
            return
        if a["type"] == "local":
            pw, ok = QInputDialog.getText(self, "Пароль", f"Пароль для {a['name']}:", QLineEdit.EchoMode.Password)
            if not ok:
                return
            if hash_pw(pw, a["salt"]) != a["pw"]:
                QMessageBox.warning(self, "Ошибка", "Неверный пароль")
                return
        self.set_active(a)

    def delete(self):
        a = self.selected()
        if not a:
            return
        self.win.cfg["accounts"] = [x for x in self.win.cfg["accounts"] if x["id"] != a["id"]]
        if self.win.cfg["active"] == a["id"]:
            self.win.cfg["active"] = None
        self.win.cfg.save()
        self.win.refresh_account()
        self.fill()

    def _store(self, acc):
        accs = self.win.cfg["accounts"]
        for i, x in enumerate(accs):
            if x["id"] == acc["id"] or (acc["type"] == "microsoft" and x["type"] == "microsoft" and x["uuid"] == acc["uuid"]):
                acc["id"] = x["id"]
                accs[i] = acc
                break
        else:
            accs.append(acc)
        self.set_active(acc)

    def add_ms(self):
        d = MsDialog(self)
        if d.exec() and d.acc:
            self._store(d.acc)

    def add_local(self):
        d = LocalDialog(self, self.win.cfg)
        if d.exec() and d.acc:
            self._store(d.acc)


# ───────────────────────── запуск игры ─────────────────────────
def client_jar_for(mcv, repo=""):
    """Клиент Nizex для версии Minecraft: сам качается из GitHub Releases (репозиторий user/repo)."""
    CLIENT_DIR.mkdir(parents=True, exist_ok=True)
    target = CLIENT_DIR / f"nizex-client-{mcv}.jar"
    repo = repo.strip() or DEFAULT_CLIENT_REPO
    if repo.strip():
        fresh = target.exists() and time.time() - target.stat().st_mtime < 86400
        if not fresh:
            try:
                url = f"https://github.com/{repo.strip()}/releases/latest/download/nizex-client-{mcv}.jar"
                req = urllib.request.Request(url, headers={"User-Agent": "NizexLauncher/1.0"})
                data = urllib.request.urlopen(req, timeout=40).read()
                if data[:2] == b"PK":
                    target.write_bytes(data)
            except Exception:
                pass
    for d in BUNDLED_DIRS + [CLIENT_DIR]:
        try:
            for j in sorted(d.glob(f"nizex-client-{mcv}*.jar")):
                if "sources" not in j.name and "dev" not in j.name:
                    return j
        except Exception:
            pass
    if mcv == "1.21.4" and CLIENT_JAR.exists():
        return CLIENT_JAR
    return None


def ensure_client(vid, mods, cb, repo=""):
    """Nizex Client как часть игры: НЕ кладётся в mods, а подключается скрытно через -Dfabric.addMods.
    Возвращает (список jar-файлов, заметка-если-что-то-не-вышло)."""
    m = re.search(r"(\d+\.\d+(?:\.\d+)?)$", vid)
    if "fabric" not in vid.lower() or not m:
        return [], None
    mcv = m.group(1)
    cb["setStatus"]("Скачиваем Nizex Client...")
    jar = client_jar_for(mcv, repo)
    if not jar:
        return [], f"Для Minecraft {mcv} клиент Nizex пока не собран (см. DEFAULT_CLIENT_REPO в лаунчере)."
    mods.mkdir(parents=True, exist_ok=True)
    for old in mods.glob("nizex-client*.jar"):   # убираем старые копии из mods, чтобы не было дублей
        try:
            old.unlink()
        except Exception:
            pass
    paths = [str(jar)]
    if any(f.name.lower().startswith("fabric-api") for f in mods.iterdir()):
        return paths, None
    api = CLIENT_DIR / f"fabric-api-{mcv}.jar"
    if not api.exists():
        cb["setStatus"]("Скачиваем Fabric API...")
        try:
            ua = {"User-Agent": "NizexLauncher/1.0"}
            q = urllib.parse.urlencode({"game_versions": json.dumps([mcv]), "loaders": '["fabric"]'})
            req = urllib.request.Request("https://api.modrinth.com/v2/project/fabric-api/version?" + q, headers=ua)
            data = json.load(urllib.request.urlopen(req, timeout=20))
            req = urllib.request.Request(data[0]["files"][0]["url"], headers=ua)
            api.write_bytes(urllib.request.urlopen(req, timeout=90).read())
        except Exception:
            return paths, "Не удалось скачать Fabric API — проверь интернет."
    paths.append(str(api))
    return paths, None


def launch_task(cb, vid, acc, ram, res, jvm, server, client=True, repo="", accent=""):
    cb["setStatus"]("Проверка аккаунта...")
    if acc["type"] == "microsoft":
        r = mll.microsoft_account.complete_refresh(CLIENT_ID, None, REDIRECT, acc["refresh"])
        acc["refresh"] = r["refresh_token"]
        token, name, uid = r["access_token"], r["name"], r["id"]
    else:
        token, name, uid = "0", acc["name"], acc["uuid"]
    exe = None
    try:
        info = mll.runtime.get_version_runtime_information(vid, str(MC_DIR))
        if info:
            cb["setStatus"]("Проверка Java...")
            mll.runtime.install_jvm_runtime(info["name"], str(MC_DIR), callback=cb)
            exe = mll.runtime.get_executable_path(info["name"], str(MC_DIR))
    except Exception:
        exe = None
    gamedir = INST / vid
    (gamedir / "mods").mkdir(parents=True, exist_ok=True)
    client_paths = []
    if client:
        client_paths, _ = ensure_client(vid, gamedir / "mods", cb, repo)
    args = [f"-Xmx{ram}G", f"-Xms{min(ram, 2)}G"]
    if jvm.strip():
        args += shlex.split(jvm)
    if client_paths:
        args.append("-Dfabric.addMods=" + os.pathsep.join(client_paths))
    if accent:
        args.append("-Dnizex.accent=" + accent.lstrip("#"))
    opts = {"username": name, "uuid": uid, "token": token, "gameDirectory": str(gamedir),
            "jvmArguments": args, "launcherName": "Nizex", "launcherVersion": "1.0"}
    if exe:
        opts["executablePath"] = exe
    if "x" in res:
        rw, rh = res.split("x")
        opts.update({"customResolution": True, "resolutionWidth": rw, "resolutionHeight": rh})
    if server:
        host, _, port = server.partition(":")
        opts["server"] = host
        if port:
            opts["port"] = port
    cb["setStatus"]("Запуск игры...")
    cmd = mll.command.get_minecraft_command(vid, str(MC_DIR), opts)
    log = open(gamedir / "nizex_launch.log", "w", encoding="utf-8", errors="ignore")
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    subprocess.Popen(cmd, cwd=str(gamedir), stdout=log, stderr=subprocess.STDOUT, creationflags=flags)
    return True


# ───────────────────────── виджеты ─────────────────────────
class Logo(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        self.setFixedSize(520, 150)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        f = QFont("Segoe UI", 76)
        f.setItalic(True)
        f.setWeight(QFont.Weight.Black)
        fm = QFontMetrics(f)
        tw = fm.horizontalAdvance("Nizex")
        path = QPainterPath()
        path.addText((self.width() - tw) / 2, self.height() / 2 + (fm.ascent() - fm.descent()) / 2, f, "Nizex")
        acc = QColor(self.win.th["acc"])
        for wd, al in ((18, 28), (11, 50), (6, 90)):
            c = QColor(acc); c.setAlpha(al)
            pen = QPen(c, wd); pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.strokePath(path, pen)
        g = QLinearGradient(0, 20, 0, 130)
        g.setColorAt(0, QColor("#ffffff")); g.setColorAt(1, QColor("#c9bcff"))
        p.fillPath(path, QBrush(g))
        pen = QPen(QColor(20, 10, 40, 200), 2); pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.strokePath(path, pen)


class ClickFrame(QFrame):
    clicked = pyqtSignal()

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()


def card(title=None):
    f = QFrame()
    f.setObjectName("card")
    lay = QVBoxLayout(f)
    lay.setContentsMargins(16, 14, 16, 14)
    lay.setSpacing(8)
    if title:
        t = QLabel(title)
        t.setObjectName("cap")
        lay.addWidget(t)
    return f, lay


def page_title(text):
    l = QLabel(text)
    l.setObjectName("h1")
    return l


def qss(th):
    a, a2 = th["acc"], th["acc2"]
    return f"""
QWidget{{color:#f4f0ff;font-family:'Segoe UI','Inter',Arial;font-size:14px;}}
QLabel{{background:transparent;}}
QFrame#sidebar{{background:{rgba('#060312',205)};border-right:1px solid {rgba('#ffffff',22)};}}
QFrame#card{{background:{rgba('#0a0620',195)};border:1px solid {rgba(a,95)};border-radius:14px;}}
QFrame#acc{{background:{rgba('#0a0620',200)};border:1px solid {rgba(a,95)};border-radius:14px;}}
QLabel#h1{{font-size:26px;font-weight:700;}}
QLabel#cap{{color:{a2};font-size:12px;font-weight:600;}}
QLabel#muted{{color:rgba(255,255,255,150);font-size:12px;}}
QLabel#slogan{{font-size:15px;font-weight:600;letter-spacing:3px;}}
QLabel#brand{{font-size:46px;font-weight:900;font-style:italic;color:{a2};}}
QLabel#avatar{{background:{a};border-radius:8px;font-size:20px;font-weight:700;}}
QPushButton{{background:{rgba(a,170)};border:none;border-radius:8px;padding:8px 14px;font-weight:600;}}
QPushButton:hover{{background:{rgba(a2,210)};}}
QPushButton:disabled{{background:rgba(255,255,255,30);color:rgba(255,255,255,100);}}
QPushButton#nav{{text-align:left;padding:12px 16px;border:none;border-radius:12px;background:transparent;font-size:15px;color:rgba(255,255,255,210);}}
QPushButton#nav:hover{{background:{rgba('#ffffff',18)};}}
QPushButton#nav:checked{{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {rgba(a,215)},stop:1 {rgba(a2,90)});color:white;}}
QPushButton#play{{font-size:24px;font-weight:800;min-height:58px;border-radius:14px;
  background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {a},stop:1 {a2});}}
QPushButton#play:hover{{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {a2},stop:1 {a});}}
QPushButton#play:disabled{{background:rgba(255,255,255,40);}}
QPushButton#icon{{background:{rgba('#0a0620',195)};border:1px solid {rgba(a,95)};border-radius:14px;font-size:24px;min-width:64px;min-height:58px;}}
QPushButton#icon:hover{{background:{rgba(a,120)};}}
QPushButton#quick{{background:{rgba('#ffffff',14)};border:1px solid {rgba(a,70)};border-radius:12px;min-height:62px;font-size:13px;}}
QPushButton#quick:hover{{background:{rgba(a,120)};}}
QPushButton#win{{background:transparent;border:none;border-radius:0;font-size:16px;min-width:42px;max-width:42px;min-height:30px;padding:0;}}
QPushButton#win:hover{{background:rgba(255,255,255,35);}}
QPushButton#winclose:hover{{background:#d6334a;}}
QComboBox{{background:{rgba('#ffffff',16)};border:1px solid {rgba(a,80)};border-radius:8px;padding:8px 12px;font-size:16px;font-weight:600;}}
QComboBox::drop-down{{border:none;width:26px;}}
QComboBox QAbstractItemView{{background:#120a26;border:1px solid {a};selection-background-color:{a};outline:0;}}
QLineEdit{{background:{rgba('#ffffff',16)};border:1px solid {rgba(a,90)};border-radius:8px;padding:8px 12px;}}
QListWidget{{background:{rgba('#000000',70)};border:1px solid {rgba(a,70)};border-radius:10px;padding:4px;outline:0;}}
QListWidget::item{{padding:7px;border-radius:6px;}}
QListWidget::item:selected{{background:{rgba(a,170)};}}
QProgressBar{{background:{rgba('#ffffff',20)};border:none;border-radius:6px;height:12px;text-align:center;font-size:10px;}}
QProgressBar::chunk{{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {a},stop:1 {a2});border-radius:6px;}}
QCheckBox::indicator{{width:18px;height:18px;border-radius:5px;border:1px solid {a};background:rgba(255,255,255,20);}}
QCheckBox::indicator:checked{{background:{a};}}
QDialog{{background:#120a26;}}
QMessageBox{{background:#120a26;}}
QScrollBar:vertical{{background:transparent;width:8px;}}
QScrollBar::handle:vertical{{background:{rgba(a,150)};border-radius:4px;min-height:24px;}}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{{height:0;}}
"""


# ───────────────────────── страницы ─────────────────────────
class HomePage(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        root = QHBoxLayout(self)
        root.setContentsMargins(24, 0, 24, 24)
        root.setSpacing(20)

        left = QVBoxLayout()
        left.addStretch(2)
        left.addWidget(Logo(win), 0, Qt.AlignmentFlag.AlignHCenter)
        sl = QLabel("ИГРАЙ. НАСЛАЖДАЙСЯ. ПОБЕЖДАЙ.")
        sl.setObjectName("slogan")
        sl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        left.addWidget(sl)
        left.addStretch(3)

        self.status = QLabel("")
        self.status.hide()
        self.bar = QProgressBar()
        self.bar.hide()
        left.addWidget(self.status)
        left.addWidget(self.bar)

        sel = QHBoxLayout()
        sel.setSpacing(12)
        self.ver = QComboBox()
        self.ram = QComboBox()
        self.ram.addItems([f"{n} GB" for n in RAM_OPTIONS])
        self.ram.setCurrentText(f"{win.cfg['ram']} GB")
        self.res = QComboBox()
        self.res.addItems(RES_OPTIONS)
        self.res.setCurrentText(win.cfg["resolution"])
        for title, combo in (("🧊  Выбор версии", self.ver), ("▦  Выделение памяти (RAM)", self.ram),
                             ("🖥  Разрешение экрана", self.res)):
            f, lay = card(title)
            lay.addWidget(combo)
            sel.addWidget(f, 1)
        left.addLayout(sel)

        pr = QHBoxLayout()
        pr.setSpacing(12)
        self.play = QPushButton("▶   Играть")
        self.play.setObjectName("play")
        self.play.clicked.connect(win.play)
        pr.addWidget(self.play, 1)
        fb = QPushButton("📁")
        fb.setObjectName("icon")
        fb.setToolTip("Открыть папку игры выбранной версии")
        fb.clicked.connect(win.open_game_folder)
        pr.addWidget(fb)
        left.addLayout(pr)
        root.addLayout(left, 1)

        right = QVBoxLayout()
        right.setSpacing(16)
        nf, nl = card("⚡  Новости")
        nf.setFixedWidth(300)
        t = QLabel("Nizex Launcher 1.0")
        t.setStyleSheet("font-size:16px;font-weight:700;")
        nl.addWidget(t)
        nl.addWidget(QLabel("Выбери версию, закинь в неё моды и играй. Тема меняется в настройках."))
        d = QLabel(date.today().strftime("🕓  %d.%m.%Y"))
        d.setObjectName("muted")
        nl.addWidget(d)
        nl.itemAt(1).widget().setWordWrap(True)
        right.addWidget(nf)

        qf, ql = card("⚡  Быстрый доступ")
        qf.setFixedWidth(300)
        grid = QGridLayout()
        grid.setSpacing(8)
        for i, (txt, idx) in enumerate((("🖥\nСервера", 3), ("🧩\nМоды", 2), ("🎨\nТемы", 4), ("⚙\nНастройки", 4))):
            b = QPushButton(txt)
            b.setObjectName("quick")
            b.clicked.connect(lambda _, k=idx: win.goto(k))
            grid.addWidget(b, i // 2, i % 2)
        ql.addLayout(grid)
        right.addWidget(qf)
        right.addStretch(1)
        root.addLayout(right)

        self.ver.currentTextChanged.connect(win.on_version)
        self.ram.currentTextChanged.connect(self.on_ram)
        self.res.currentTextChanged.connect(self.on_res)

    def on_ram(self, t):
        self.win.cfg["ram"] = int(t.split()[0])
        self.win.cfg.save()

    def on_res(self, t):
        self.win.cfg["resolution"] = t
        self.win.cfg.save()


class VersionsPage(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        self.all = []
        self.loaded = False
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 0, 24, 24)
        root.addWidget(page_title("Версии"))
        row = QHBoxLayout()
        row.setSpacing(16)

        lf, ll = card("Установить новую версию")
        top = QHBoxLayout()
        self.loader = QComboBox()
        self.loader.addItems(["Nizex Client (встроенный)", "Vanilla", "Forge"])
        self.snap = QCheckBox("Снапшоты")
        self.snap.stateChanged.connect(self.fill_all)
        top.addWidget(self.loader, 1)
        top.addWidget(self.snap)
        ll.addLayout(top)
        self.list = QListWidget()
        ll.addWidget(self.list, 1)
        self.msg = QLabel("")
        self.msg.setObjectName("muted")
        self.msg.setWordWrap(True)
        ll.addWidget(self.msg)
        self.bar = QProgressBar()
        self.bar.hide()
        ll.addWidget(self.bar)
        self.btn = QPushButton("Установить")
        self.btn.clicked.connect(self.install)
        ll.addWidget(self.btn)
        row.addWidget(lf, 3)

        rf, rl = card("Установленные")
        self.inst = QListWidget()
        rl.addWidget(self.inst, 1)
        d = QPushButton("Удалить версию")
        d.clicked.connect(self.remove)
        rl.addWidget(d)
        row.addWidget(rf, 2)
        root.addLayout(row, 1)

    def load_list(self):
        self.loaded = True
        self.msg.setText("Загружаем список версий...")

        def job(cb):
            return mll.utils.get_version_list()
        self.w = TaskWorker(job)
        self.w.ok.connect(self.got_list)
        self.w.err.connect(lambda e: self.msg.setText(f"Не удалось получить список (нет интернета?): {e}"))
        self.w.start()

    def got_list(self, lst):
        self.all = lst
        self.msg.setText("")
        self.fill_all()

    def fill_all(self):
        self.list.clear()
        for v in self.all:
            if v["type"] == "release" or (self.snap.isChecked() and v["type"] == "snapshot"):
                self.list.addItem(v["id"])

    def fill_installed(self, ids):
        self.inst.clear()
        self.inst.addItems(ids)

    def install(self):
        it = self.list.currentItem()
        if not it:
            self.msg.setText("Выбери версию в списке")
            return
        mcv, loader = it.text(), self.loader.currentText()
        before = set(self.win.installed())
        repo = self.win.cfg["client_repo"]

        def job(cb):
            note = None
            if loader.startswith("Nizex"):
                if not mll.fabric.is_minecraft_version_supported(mcv):
                    raise Exception("Fabric не поддерживает эту версию")
                mll.fabric.install_fabric(mcv, str(MC_DIR), callback=cb)
                for v in [x["id"] for x in mll.utils.get_installed_versions(str(MC_DIR))]:
                    if "fabric" in v.lower() and v.endswith(mcv):
                        note = ensure_client(v, INST / v / "mods", cb, repo)[1] or note
            elif loader == "Forge":
                fv = mll.forge.find_forge_version(mcv)
                if not fv:
                    raise Exception("Для этой версии нет Forge")
                mll.forge.install_forge_version(fv, str(MC_DIR), callback=cb)
            else:
                mll.install.install_minecraft_version(mcv, str(MC_DIR), callback=cb)
            return note
        self.btn.setEnabled(False)
        self.bar.show()
        self.w = TaskWorker(job)
        self.w.status.connect(self.msg.setText)
        self.w.prog.connect(lambda v, m: (self.bar.setMaximum(m or 0), self.bar.setValue(v)))

        def ok(note):
            self.btn.setEnabled(True); self.bar.hide()
            self.msg.setText("Готово! " + (note or ("Nizex Client установлен." if loader.startswith("Nizex") else "")))
            new = [v for v in self.win.installed() if v not in before]
            self.win.refresh_versions(select=new[0] if new else None)

        def err(e):
            self.btn.setEnabled(True); self.bar.hide(); self.msg.setText(f"Ошибка: {e}")
        self.w.ok.connect(ok)
        self.w.err.connect(err)
        self.w.start()

    def remove(self):
        it = self.inst.currentItem()
        if not it:
            return
        v = it.text()
        if QMessageBox.question(self, "Удалить", f"Удалить версию {v}?\nПапка с модами и мирами останется в instances.") \
                == QMessageBox.StandardButton.Yes:
            shutil.rmtree(MC_DIR / "versions" / v, ignore_errors=True)
            self.win.refresh_versions()


class ModsPage(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 0, 24, 24)
        root.addWidget(page_title("Моды"))
        f, lay = card("Версия")
        self.combo = QComboBox()
        self.combo.currentTextChanged.connect(self.on_change)
        lay.addWidget(self.combo)
        self.path = QLabel("")
        self.path.setObjectName("muted")
        lay.addWidget(self.path)
        note = QLabel("У каждой версии своя папка mods. Моды работают только на версиях с Fabric или Forge "
                      "(ставятся во вкладке «Версии»).")
        note.setObjectName("muted")
        note.setWordWrap(True)
        lay.addWidget(note)
        self.list = QListWidget()
        self.list.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        lay.addWidget(self.list, 1)
        r = QHBoxLayout()
        for text, fn in (("➕ Добавить моды", self.add), ("⏯ Вкл/выкл", self.toggle),
                         ("🗑 Удалить", self.delete), ("📁 Открыть папку", self.open)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            r.addWidget(b)
        lay.addLayout(r)
        root.addWidget(f, 1)

    def mods_dir(self):
        v = self.combo.currentText()
        if not v:
            return None
        d = INST / v / "mods"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def on_change(self, t):
        if t:
            self.win.home.ver.blockSignals(True)
            self.win.home.ver.setCurrentText(t)
            self.win.home.ver.blockSignals(False)
            self.win.cfg["version"] = t
            self.win.cfg.save()
        self.refresh()

    def refresh(self):
        self.list.clear()
        d = self.mods_dir()
        if not d:
            self.path.setText("Сначала установи версию")
            return
        self.path.setText(str(d))
        for f in sorted(d.iterdir()):
            if f.name == "nizex-client.jar" or f.name.lower().startswith("fabric-api"):
                continue  # встроенный клиент — не показываем как обычный мод
            if f.is_file():
                self.list.addItem(f.name + ("   (выключен)" if f.suffix == ".disabled" else ""))

    def names(self):
        return [i.text().replace("   (выключен)", "") for i in self.list.selectedItems()]

    def add(self):
        d = self.mods_dir()
        if not d:
            return
        files, _ = QFileDialog.getOpenFileNames(self, "Выбери моды", "", "Моды (*.jar);;Все файлы (*)")
        for f in files:
            shutil.copy2(f, d / Path(f).name)
        self.refresh()

    def delete(self):
        d = self.mods_dir()
        for n in self.names():
            try:
                (d / n).unlink()
            except Exception:
                pass
        self.refresh()

    def toggle(self):
        d = self.mods_dir()
        for n in self.names():
            f = d / n
            f.rename(f.with_suffix("") if f.suffix == ".disabled" else f.with_name(f.name + ".disabled"))
        self.refresh()

    def open(self):
        d = self.mods_dir()
        if d:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(d)))


class ServersPage(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 0, 24, 24)
        root.addWidget(page_title("Серверы"))
        f, lay = card("Свои серверы")
        self.list = QListWidget()
        lay.addWidget(self.list, 1)
        self.info = QLabel("")
        self.info.setObjectName("muted")
        lay.addWidget(self.info)
        r = QHBoxLayout()
        for text, fn in (("➕ Добавить", self.add), ("🗑 Удалить", self.delete),
                         ("▶ Заходить при запуске", self.select), ("✖ Сбросить", self.reset)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            r.addWidget(b)
        lay.addLayout(r)
        root.addWidget(f, 1)
        self.fill()

    def fill(self):
        self.list.clear()
        for s in self.win.cfg["servers"]:
            self.list.addItem(f"{s['name']}   —   {s['addr']}")
        sel = self.win.cfg["server_sel"]
        self.info.setText(f"При запуске игра сразу зайдёт на: {sel}" if sel else "Автозаход на сервер выключен")

    def add(self):
        name, ok = QInputDialog.getText(self, "Сервер", "Название:")
        if not ok or not name.strip():
            return
        addr, ok = QInputDialog.getText(self, "Сервер", "Адрес (ip или ip:порт):")
        if not ok or not addr.strip():
            return
        self.win.cfg["servers"].append({"name": name.strip(), "addr": addr.strip()})
        self.win.cfg.save()
        self.fill()

    def delete(self):
        i = self.list.currentRow()
        if i >= 0:
            self.win.cfg["servers"].pop(i)
            self.win.cfg.save()
            self.fill()

    def select(self):
        i = self.list.currentRow()
        if i >= 0:
            self.win.cfg["server_sel"] = self.win.cfg["servers"][i]["addr"]
            self.win.cfg.save()
            self.fill()

    def reset(self):
        self.win.cfg["server_sel"] = None
        self.win.cfg.save()
        self.fill()


class SettingsPage(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 0, 24, 24)
        root.addWidget(page_title("Настройки"))

        tf, tl = card("Тема лаунчера")
        row = QHBoxLayout()
        row.setSpacing(12)
        self.group = QButtonGroup(self)
        self.btns = {}
        for key, th in THEMES.items():
            b = QPushButton(f"{th['icon']}\n{th['name']}")
            b.setCheckable(True)
            b.setStyleSheet(
                f"QPushButton{{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {th['sky'][0]},stop:1 {th['acc']});"
                f"border:3px solid transparent;border-radius:14px;min-height:90px;font-size:16px;font-weight:700;}}"
                f"QPushButton:checked{{border:3px solid white;}}")
            b.clicked.connect(lambda _, k=key: win.set_theme(k))
            self.group.addButton(b)
            self.btns[key] = b
            row.addWidget(b)
        tl.addLayout(row)
        hint = QLabel(f"Свои фоны: положи картинки winter / summer / autumn / end / spring (png или jpg) в папку тем.")
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        tl.addWidget(hint)
        ob = QPushButton("📁 Открыть папку тем")
        ob.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(THEMES_DIR))))
        tl.addWidget(ob, 0, Qt.AlignmentFlag.AlignLeft)
        root.addWidget(tf)

        af, al = card("Цвет оформления")
        arow = QHBoxLayout()
        arow.setSpacing(8)
        for col in ACCENT_PRESETS:
            sw = QPushButton()
            sw.setFixedSize(38, 38)
            sw.setStyleSheet(f"QPushButton{{background:{col};border:2px solid rgba(255,255,255,90);border-radius:19px;}}"
                             f"QPushButton:hover{{border:2px solid white;}}")
            sw.clicked.connect(lambda _, c=col: self.set_accent(c))
            arow.addWidget(sw)
        pick = QPushButton("🎨 Свой цвет...")
        pick.clicked.connect(self.pick_accent)
        rst = QPushButton("Сбросить")
        rst.clicked.connect(lambda: self.set_accent(""))
        arow.addSpacing(10)
        arow.addWidget(pick)
        arow.addWidget(rst)
        arow.addStretch(1)
        al.addLayout(arow)
        ah = QLabel("Цвет применяется к лаунчеру и к меню Nizex Client в игре (правый Shift). В игре его тоже можно поменять.")
        ah.setObjectName("muted")
        ah.setWordWrap(True)
        al.addWidget(ah)
        root.addWidget(af)

        gf, gl = card("Игра")
        gl.addWidget(QLabel("Доп. аргументы Java (необязательно)"))
        self.jvm = QLineEdit(win.cfg["jvm_args"])
        self.jvm.editingFinished.connect(self.save_jvm)
        gl.addWidget(self.jvm)
        self.close_cb = QCheckBox("Закрывать лаунчер после запуска игры")
        self.close_cb.setChecked(win.cfg["close_on_launch"])
        self.close_cb.stateChanged.connect(self.save_close)
        gl.addWidget(self.close_cb)
        gl.addWidget(QLabel("Репозиторий GitHub с клиентом Nizex (user/repo) — откуда лаунчер сам берёт клиент"))
        self.repo = QLineEdit(win.cfg["client_repo"])
        self.repo.setPlaceholderText("например: myname/nizex-client")
        self.repo.editingFinished.connect(self.save_repo)
        gl.addWidget(self.repo)
        self.client_cb = QCheckBox("Встроенный Nizex Client в игре (меню на правый Shift)")
        self.client_cb.setChecked(win.cfg["nizex_client"])
        self.client_cb.stateChanged.connect(self.save_client)
        gl.addWidget(self.client_cb)
        cj = QPushButton("📦 Добавить мод Nizex Client (.jar)")
        cj.clicked.connect(self.pick_client)
        gl.addWidget(cj, 0, Qt.AlignmentFlag.AlignLeft)
        fb = QPushButton("📁 Открыть папку лаунчера")
        fb.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(BASE))))
        gl.addWidget(fb, 0, Qt.AlignmentFlag.AlignLeft)
        root.addWidget(gf)
        root.addStretch(1)
        self.btns[win.cfg["theme"]].setChecked(True)

    def set_accent(self, col):
        self.win.cfg["accent"] = col
        self.win.cfg.save()
        apply_accent(col)
        self.win.set_theme(self.win.key, save=False)
        for key, th in THEMES.items():
            self.btns[key].setStyleSheet(
                f"QPushButton{{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {th['sky'][0]},stop:1 {th['acc']});"
                f"border:3px solid transparent;border-radius:14px;min-height:90px;font-size:16px;font-weight:700;}}"
                f"QPushButton:checked{{border:3px solid white;}}")

    def pick_accent(self):
        start = QColor(self.win.cfg["accent"] or THEMES[self.win.key]["acc"])
        c = QColorDialog.getColor(start, self, "Цвет оформления")
        if c.isValid():
            self.set_accent(c.name())

    def save_jvm(self):
        self.win.cfg["jvm_args"] = self.jvm.text()
        self.win.cfg.save()

    def save_repo(self):
        self.win.cfg["client_repo"] = self.repo.text().strip()
        self.win.cfg.save()

    def save_client(self):
        self.win.cfg["nizex_client"] = self.client_cb.isChecked()
        self.win.cfg.save()

    def pick_client(self):
        f, _ = QFileDialog.getOpenFileName(self, "Мод Nizex Client (.jar)", "", "Jar (*.jar)")
        if not f:
            return
        name = Path(f).name
        if not re.match(r"nizex-client-\d+\.\d+", name):
            v, ok = QInputDialog.getText(self, "Версия", "Для какой версии Minecraft этот мод? (например 1.21.4)", text="1.21.4")
            if not ok or not v.strip():
                return
            name = f"nizex-client-{v.strip()}.jar"
        CLIENT_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, CLIENT_DIR / name)
        QMessageBox.information(self, "Готово", f"Сохранено как {name}. Он ставится в Fabric-версии автоматически при установке и запуске.")

    def save_close(self):
        self.win.cfg["close_on_launch"] = self.close_cb.isChecked()
        self.win.cfg.save()


class AboutPage(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 0, 24, 24)
        root.addWidget(page_title("О лаунчере"))
        f, lay = card()
        t = QLabel(f"Nizex Minecraft Launcher {APP_VERSION}\n\n"
                   f"Данные лаунчера: {BASE}\n"
                   "Моды каждой версии: instances/<версия>/mods\n\n"
                   "Аккаунты: Microsoft или локальный логин + пароль (для серверов с офлайн-режимом).")
        t.setWordWrap(True)
        lay.addWidget(t)
        upd = QPushButton("🔄 Проверить обновления")
        upd.clicked.connect(lambda: self.win.check_update(manual=True))
        lay.addWidget(upd)
        root.addWidget(f)
        root.addStretch(1)


# ───────────────────────── главное окно ─────────────────────────
class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.cfg = Cfg()
        apply_accent(self.cfg["accent"])
        self.th = THEMES.get(self.cfg["theme"], THEMES["end"])
        self.key = self.cfg["theme"] if self.cfg["theme"] in THEMES else "end"
        self.scene = None
        self.parts = []
        self.t = 0
        self.worker = None
        self.setWindowTitle("Nizex Minecraft Launcher")
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.resize(1200, 720)
        self.setMinimumSize(1020, 640)

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # сайдбар
        sb = QFrame()
        sb.setObjectName("sidebar")
        sb.setFixedWidth(220)
        sl = QVBoxLayout(sb)
        sl.setContentsMargins(14, 16, 14, 14)
        sl.setSpacing(6)
        head = QHBoxLayout()
        brand = QLabel("N")
        brand.setObjectName("brand")
        head.addWidget(brand)
        ht = QLabel("<b style='font-size:22px'>Nizex</b><br><span style='color:#aaa;font-size:11px'>Minecraft Launcher</span>")
        head.addWidget(ht, 1)
        sl.addLayout(head)
        sl.addSpacing(14)

        self.stack = QStackedWidget()
        self.home = HomePage(self)
        self.versions = VersionsPage(self)
        self.mods = ModsPage(self)
        self.servers = ServersPage(self)
        self.settings = SettingsPage(self)
        self.about = AboutPage(self)
        for pg in (self.home, self.versions, self.mods, self.servers, self.settings, self.about):
            self.stack.addWidget(pg)

        self.navgroup = QButtonGroup(self)
        self.navbtns = []
        for i, txt in enumerate(("🏠  Главная", "🧊  Версии", "🧩  Моды", "🖥  Серверы", "⚙  Настройки", "ℹ  О лаунчере")):
            b = QPushButton(txt)
            b.setObjectName("nav")
            b.setCheckable(True)
            b.clicked.connect(lambda _, k=i: self.goto(k))
            self.navgroup.addButton(b)
            self.navbtns.append(b)
            sl.addWidget(b)
        self.navbtns[0].setChecked(True)
        sl.addStretch(1)

        self.accf = ClickFrame()
        self.accf.setObjectName("acc")
        self.accf.setCursor(Qt.CursorShape.PointingHandCursor)
        al = QHBoxLayout(self.accf)
        al.setContentsMargins(10, 8, 10, 8)
        self.avatar = QLabel("?")
        self.avatar.setObjectName("avatar")
        self.avatar.setFixedSize(42, 42)
        self.avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        al.addWidget(self.avatar)
        self.acc_lbl = QLabel("")
        al.addWidget(self.acc_lbl, 1)
        al.addWidget(QLabel("⌄"))
        self.accf.clicked.connect(self.open_accounts)
        sl.addWidget(self.accf)
        outer.addWidget(sb)

        # правая часть
        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(0)
        bar = QHBoxLayout()
        bar.setContentsMargins(0, 0, 0, 0)
        bar.setSpacing(0)
        bar.addStretch(1)
        for sym, fn, name in (("—", self.showMinimized, "win"), ("☐", self.toggle_max, "win"), ("✕", self.close, "winclose")):
            b = QPushButton(sym)
            b.setObjectName("win")
            if name == "winclose":
                b.setObjectName("win")
                b.setProperty("close", True)
            b.clicked.connect(fn)
            bar.addWidget(b)
            if name == "winclose":
                self.close_btn = b
        right.addLayout(bar)
        right.addWidget(self.stack, 1)
        grip = QSizeGrip(self)
        right.addWidget(grip, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom)
        outer.addLayout(right, 1)

        self.scene_timer = QTimer(self)
        self.scene_timer.setSingleShot(True)
        self.scene_timer.timeout.connect(self.rebuild_scene)
        self.anim = QTimer(self)
        self.anim.timeout.connect(self.tick)
        self.anim.start(40)

        self.set_theme(self.key, save=False)
        self.refresh_versions()
        self.refresh_account()

    # ── тема и фон ──
    def set_theme(self, key, save=True):
        self.key = key
        self.th = THEMES[key]
        self.cfg["theme"] = key
        if save:
            self.cfg.save()
        self.setStyleSheet(qss(self.th) + "QPushButton#win[close=true]:hover{background:#d6334a;}")
        self.settings.btns[key].setChecked(True)
        self.rebuild_scene()
        self.spawn_particles()
        self.update()

    def rebuild_scene(self):
        self.scene = build_scene(self.key, max(self.width(), 200), max(self.height(), 200))
        self.update()

    def resizeEvent(self, e):
        self.scene_timer.start(120)
        super().resizeEvent(e)

    def spawn_particles(self):
        kind, cols = self.th["part"]
        self.parts = [self.new_particle(kind, cols, True) for _ in range(35 if kind == "pollen" else 75)]

    def new_particle(self, kind, cols, rand_y=False):
        w, h = max(self.width(), 200), max(self.height(), 200)
        r = random.random
        x = r() * w
        y = r() * h if rand_y else (h + 10 if kind == "end" else -10)
        if kind == "snow":   vx, vy, s = r() * .6 - .3, .8 + r() * 1.4, 3 + r() * 3
        elif kind == "petal": vx, vy, s = .6 + r() * .8, .8 + r() * .8, 4 + r() * 2
        elif kind == "leaf":  vx, vy, s = .8 + r(), .9 + r() * .9, 5 + r() * 3
        elif kind == "pollen": vx, vy, s = .1 + r() * .4, r() * .6 - .3, 3 + r()
        else:                 vx, vy, s = r() * .4 - .2, -(.6 + r() * .8), 3 + r() * 2
        return [x, y, vx, vy, s, r() * 6.28, QColor(random.choice(cols))]

    def tick(self):
        if self.isMinimized():
            return
        w, h = self.width(), self.height()
        kind, cols = self.th["part"]
        for i, p_ in enumerate(self.parts):
            p_[5] += .05
            p_[0] += p_[2] + math.sin(p_[5]) * .6
            p_[1] += p_[3]
            if p_[1] > h + 12 or p_[1] < -14 or p_[0] > w + 12 or p_[0] < -14:
                self.parts[i] = self.new_particle(kind, cols)
                if kind in ("petal", "leaf") and random.random() < .5:
                    self.parts[i][0], self.parts[i][1] = -10, random.random() * h
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        if self.scene:
            p.drawPixmap(self.rect(), self.scene)
        p.fillRect(self.rect(), QColor(0, 0, 0, 60))
        p.setPen(Qt.PenStyle.NoPen)
        for x, y, _, _, s, _, c in self.parts:
            p.setBrush(c)
            p.drawRect(QRectF(x, y, s, s))

    # ── окно ──
    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and e.position().y() < 46 and self.windowHandle():
            self.windowHandle().startSystemMove()

    def mouseDoubleClickEvent(self, e):
        if e.position().y() < 46:
            self.toggle_max()

    def toggle_max(self):
        self.showNormal() if self.isMaximized() else self.showMaximized()

    def goto(self, i):
        self.stack.setCurrentIndex(i)
        self.navbtns[min(i, 5)].setChecked(True)
        if i == 1 and not self.versions.loaded:
            self.versions.load_list()
        if i == 2:
            self.mods.refresh()
        if i == 3:
            self.servers.fill()

    # ── версии и аккаунт ──
    def installed(self):
        try:
            return [v["id"] for v in mll.utils.get_installed_versions(str(MC_DIR))]
        except Exception:
            return []

    def refresh_versions(self, select=None):
        ids = self.installed()
        cur = select or self.cfg["version"]
        for combo in (self.home.ver, self.mods.combo):
            combo.blockSignals(True)
            combo.clear()
            combo.addItems(ids)
            if cur in ids:
                combo.setCurrentText(cur)
            combo.blockSignals(False)
        if ids:
            self.cfg["version"] = self.home.ver.currentText()
            self.cfg.save()
        self.versions.fill_installed(ids)
        self.mods.refresh()

    def on_version(self, t):
        if not t:
            return
        self.cfg["version"] = t
        self.cfg.save()
        self.mods.combo.blockSignals(True)
        self.mods.combo.setCurrentText(t)
        self.mods.combo.blockSignals(False)
        self.mods.refresh()

    def active_account(self):
        return next((a for a in self.cfg["accounts"] if a["id"] == self.cfg["active"]), None)

    def refresh_account(self):
        a = self.active_account()
        if a:
            self.avatar.setText(a["name"][:1].upper())
            kind = "Microsoft" if a["type"] == "microsoft" else "Локальный"
            self.acc_lbl.setText(f"<b>{a['name']}</b><br><span style='color:#5dd96b;font-size:11px'>● {kind}</span>")
        else:
            self.avatar.setText("?")
            self.acc_lbl.setText("<b>Войти</b><br><span style='color:#aaa;font-size:11px'>Нет аккаунта</span>")

    def open_accounts(self):
        AccountsDialog(self).exec()
        self.refresh_account()

    def open_game_folder(self):
        v = self.home.ver.currentText()
        d = INST / v if v else BASE
        d.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(d)))

    # ── запуск ──
    def play(self):
        acc = self.active_account()
        if not acc:
            self.open_accounts()
            return
        vid = self.home.ver.currentText()
        if not vid:
            QMessageBox.information(self, "Нет версии", "Сначала установи версию во вкладке «Версии».")
            self.goto(1)
            return
        ram, res = self.cfg["ram"], self.cfg["resolution"]
        jvm, server = self.cfg["jvm_args"], self.cfg["server_sel"]
        self.home.play.setEnabled(False)
        self.home.status.show()
        self.home.bar.show()
        self.worker = TaskWorker(lambda cb: launch_task(cb, vid, acc, ram, res, jvm, server, self.cfg["nizex_client"], self.cfg["client_repo"], self.cfg["accent"]))
        self.worker.status.connect(self.home.status.setText)
        self.worker.prog.connect(lambda v, m: (self.home.bar.setMaximum(m or 0), self.home.bar.setValue(v)))
        self.worker.ok.connect(self.launched)
        self.worker.err.connect(self.launch_failed)
        self.worker.start()

    # ───── обновление лаунчера ─────
    def check_update(self, manual=False):
        if getattr(self, "_upd_busy", False):
            return
        if not manual and not getattr(sys, "frozen", False):
            return   # из исходников не обновляемся, только в установленной версии
        self._upd_busy = True
        self.upd = UpdateChecker()
        self.upd.found.connect(self._update_found)
        self.upd.uptodate.connect(lambda: self._update_end(("Установлена последняя версия: " + APP_VERSION) if manual else None))
        self.upd.failed.connect(lambda e: self._update_end(("Не удалось проверить обновления: " + e) if manual else None))
        self.upd.start()

    def _update_end(self, msg=None):
        self._upd_busy = False
        if msg:
            QMessageBox.information(self, "Обновления", msg)

    def _update_found(self, build, url, notes):
        self._upd_busy = False
        if not getattr(sys, "frozen", False):
            QMessageBox.information(self, "Обновления", f"Доступна версия 1.0.{build}. Автообновление работает в установленном лаунчере.")
            return
        text = f"Доступно обновление до версии 1.0.{build} (у вас {APP_VERSION}).\n\nУстановить сейчас? Лаунчер перезапустится сам."
        if notes.strip():
            text += "\n\nЧто нового:\n" + notes.strip()[:600]
        if QMessageBox.question(self, "Обновление Nizex Launcher", text) != QMessageBox.StandardButton.Yes:
            return
        self.home.status.setText("Скачиваем обновление...")
        self.home.status.show()
        self.home.bar.show()
        self.updl = UpdateDownloader(url)
        self.updl.prog.connect(lambda v, m: (self.home.bar.setMaximum(m or 0), self.home.bar.setValue(v)))
        self.updl.done.connect(self._update_install)
        self.updl.failed.connect(lambda e: self.home.status.setText("Не удалось скачать обновление: " + e))
        self.updl.start()

    def _update_install(self, path):
        try:
            flags = (0x00000008 | 0x00000200) if os.name == "nt" else 0   # DETACHED_PROCESS | NEW_PROCESS_GROUP
            subprocess.Popen([path, "/SILENT", "/SP-", "/CLOSEAPPLICATIONS", "/NORESTART"],
                             creationflags=flags, close_fds=True)
        except Exception as e:
            QMessageBox.warning(self, "Обновление", "Не удалось запустить установщик: " + str(e))
            return
        QApplication.instance().quit()

    def launched(self, _):
        self.cfg.save()  # обновлённый refresh-токен
        self.home.play.setEnabled(True)
        self.home.bar.hide()
        self.home.status.setText("Игра запущена!")
        if self.cfg["close_on_launch"]:
            self.close()

    def launch_failed(self, e):
        self.home.play.setEnabled(True)
        self.home.bar.hide()
        self.home.status.setText("")
        self.home.status.hide()
        QMessageBox.warning(self, "Ошибка запуска", e)


def main():
    if os.name == "nt":
        try:   # своя иконка в панели задач, а не иконка Python
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Nizex.Launcher")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app.setApplicationName("Nizex Launcher")
    app.setApplicationVersion(APP_VERSION)
    ico = resource_path("nizex.ico")
    if ico.exists():
        app.setWindowIcon(QIcon(str(ico)))
    w = Window()
    w.show()
    QTimer.singleShot(2500, w.check_update)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
