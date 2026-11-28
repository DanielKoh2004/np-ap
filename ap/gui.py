"""np-ap GUI (PySide6 + Fluent widgets, same toolkit as ok-nte).

    python -m ap.gui          (or double-click run_gui.bat, which asks for admin rights)
"""
import ctypes
import logging
import os
import subprocess
import sys
import traceback

from PySide6.QtCore import QObject, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QColor, QIcon, QImage, QPixmap, QTextCursor
from PySide6.QtWidgets import (QApplication, QFrame, QGridLayout, QHBoxLayout, QLabel,
                               QSizePolicy, QVBoxLayout, QWidget)
from qfluentwidgets import (BodyLabel, CaptionLabel, CardWidget, ComboBox,
                            FluentIcon as FIF, FluentWindow, IconWidget, InfoBar, InfoBarPosition,
                            LineEdit, NavigationItemPosition, PlainTextEdit, PrimaryPushButton,
                            MessageBox, ProgressBar, PushButton, ScrollArea, SimpleCardWidget, StrongBodyLabel,
                            SubtitleLabel, SwitchButton, TitleLabel, ToolButton, isDarkTheme,
                            qconfig, setTheme, setThemeColor, Theme)

from . import __version__, config, paths, settings, updater

APP_NAME = f"np-ap {__version__} · Azur Promilia Auto Daily"
log = logging.getLogger("ap")

ACCENT = "#2f6fde"
ICON_PNG = os.path.join(paths.ASSETS, "icon", "np-ap.png")
THEMES = {"auto": Theme.AUTO, "light": Theme.LIGHT, "dark": Theme.DARK}

STATE_STYLE = {  # mission state -> (label, color)
    "claimed": ("Claimed", "#2e9e5b"),
    "claimable": ("Ready to claim", "#2f6fde"),
    "todo": ("To do", "#d9822b"),
    "unknown": ("Not found", "#8a8a8a"),
}
TASK_ICONS = {"stamina": FIF.SPEED_HIGH, "char": FIF.PEOPLE, "kibo": FIF.HEART,
              "craft": FIF.CAFE, "claim": FIF.COMPLETED, "login": FIF.POWER_BUTTON}


def pill(text, color):
    """Rounded coloured badge (readable in light and dark theme)."""
    c = QColor(color)
    return (f"background:rgba({c.red()},{c.green()},{c.blue()},40);color:{color};border-radius:10px;"
            f"padding:2px 10px;font-weight:600")


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def relaunch_as_admin():
    params = "" if paths.FROZEN else "-m ap.gui"
    ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, paths.APP_DIR, 1)
    QApplication.quit()


# --------------------------------------------------------------------------- logging → GUI
class LogBridge(QObject):
    line = Signal(str, int)


class QtLogHandler(logging.Handler):
    def __init__(self, bridge):
        super().__init__()
        self.bridge = bridge
        self.setFormatter(logging.Formatter("%(asctime)s  %(message)s", "%H:%M:%S"))

    def emit(self, record):
        try:
            self.bridge.line.emit(self.format(record), record.levelno)
        except Exception:
            pass


# --------------------------------------------------------------------------- background worker
class Worker(QThread):
    """Runs one bot job off the UI thread."""
    done = Signal(object)        # result
    failed = Signal(str)
    states = Signal(dict)

    def __init__(self, fn, *args, **kw):
        super().__init__()
        self.fn, self.args, self.kw = fn, args, kw

    def run(self):
        try:
            self.done.emit(self.fn(*self.args, **self.kw))
        except Exception as e:
            log.error("%s", traceback.format_exc())
            self.failed.emit(f"{type(e).__name__}: {e}")


# --------------------------------------------------------------------------- small widgets
def page(name):
    area = ScrollArea()
    area.setObjectName(name)
    area.setWidgetResizable(True)
    area.setStyleSheet("QScrollArea{border:none;background:transparent}")
    body = QWidget()
    body.setStyleSheet("background:transparent")
    lay = QVBoxLayout(body)
    lay.setContentsMargins(36, 24, 36, 24)
    lay.setSpacing(14)
    area.setWidget(body)
    return area, lay


class Card(SimpleCardWidget):
    def __init__(self, title, icon=None, parent=None):
        super().__init__(parent)
        self.v = QVBoxLayout(self)
        self.v.setContentsMargins(20, 16, 20, 16)
        self.v.setSpacing(10)
        head = QHBoxLayout()
        if icon:
            iw = IconWidget(icon)
            iw.setFixedSize(18, 18)
            head.addWidget(iw)
        head.addWidget(StrongBodyLabel(title))
        head.addStretch(1)
        self.head = head
        self.v.addLayout(head)


class SettingRow(QWidget):
    def __init__(self, title, desc, widget, parent=None):
        super().__init__(parent)
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 4, 0, 4)
        col = QVBoxLayout()
        col.setSpacing(0)
        col.addWidget(BodyLabel(title))
        if desc:
            c = CaptionLabel(desc)
            c.setWordWrap(True)
            c.setTextColor(QColor(120, 120, 120), QColor(160, 160, 160))
            col.addWidget(c)
        h.addLayout(col, 1)
        h.addWidget(widget, 0, Qt.AlignRight | Qt.AlignVCenter)


def choice(values, current, on_change, fmt=str):
    """Dropdown for a numeric setting (renders reliably; values stay within sane ranges)."""
    box = ComboBox()
    vals = list(values)
    if current not in vals:
        vals.append(current)
        vals.sort()
    for v in vals:
        box.addItem(fmt(v), userData=v)
    box.setCurrentIndex(vals.index(current))
    box.setMinimumWidth(120)
    box.currentIndexChanged.connect(lambda i: on_change(vals[i]))
    return box


class StatusDot(QLabel):
    def set(self, ok):
        color = "#2e9e5b" if ok is True else "#d64545" if ok is False else "#8a8a8a"
        self.setStyleSheet(f"color:{color};font-size:16px")
        self.setText("●")


# --------------------------------------------------------------------------- pages
class HomePage:
    def __init__(self, win):
        self.win = win
        self.widget, lay = page("home")

        # header banner
        banner = SimpleCardWidget()
        bh = QHBoxLayout(banner)
        bh.setContentsMargins(20, 16, 20, 16)
        logo = QLabel()
        logo.setPixmap(QPixmap(ICON_PNG).scaled(56, 56, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        bh.addWidget(logo)
        tcol = QVBoxLayout()
        tcol.setSpacing(0)
        tcol.addWidget(TitleLabel("np-ap"))
        sub = CaptionLabel(f"Azur Promilia (JP) auto-daily  ·  v{__version__}")
        tcol.addWidget(sub)
        bh.addLayout(tcol)
        bh.addStretch(1)
        self.status = QLabel()
        self.set_status("Idle", "#8a8a8a")
        bh.addWidget(self.status, 0, Qt.AlignVCenter)
        lay.addWidget(banner)

        top = QHBoxLayout()
        top.setSpacing(14)
        # connection card
        self.conn = Card("Connection", FIF.CONNECT)
        self.test_btn = PushButton(FIF.SYNC, "Test connection")
        self.test_btn.clicked.connect(win.test_connection)
        self.conn.head.addWidget(self.test_btn)
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        self.check_rows = {}
        check_icons = {"Administrator": FIF.FINGERPRINT, "Game window": FIF.GAME, "Resolution": FIF.FIT_PAGE
                       if hasattr(FIF, "FIT_PAGE") else FIF.ZOOM, "Screen capture": FIF.CAMERA
                       if hasattr(FIF, "CAMERA") else FIF.PHOTO, "Open world HUD": FIF.GLOBE
                       if hasattr(FIF, "GLOBE") else FIF.VIEW}
        for i, name in enumerate(["Administrator", "Game window", "Resolution", "Screen capture", "Open world HUD"]):
            ic = IconWidget(check_icons[name])
            ic.setFixedSize(16, 16)
            dot = StatusDot()
            dot.set(None)
            det = CaptionLabel("not tested")
            det.setWordWrap(True)
            grid.addWidget(ic, i, 0)
            grid.addWidget(BodyLabel(name), i, 1)
            grid.addWidget(dot, i, 2)
            grid.addWidget(det, i, 3)
            self.check_rows[name] = (dot, det)
        grid.setColumnStretch(3, 1)
        self.conn.v.addLayout(grid)
        self.preview = QLabel("Preview appears after a connection test")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumHeight(180)
        self.preview.setStyleSheet("color:#8a8a8a;border:1px dashed rgba(128,128,128,0.6);border-radius:8px")
        self.conn.v.addWidget(self.preview)
        top.addWidget(self.conn, 3)

        # run card
        self.runc = Card("Run", FIF.PLAY)
        self.start_btn = PrimaryPushButton(FIF.PLAY, "Start one-shot")
        self.start_btn.setMinimumHeight(44)
        self.start_btn.clicked.connect(lambda: win.start_run(None))
        self.stop_btn = PushButton(FIF.PAUSE, "Stop")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(win.stop_run)
        self.force_sw = SwitchButton()
        self.force_sw.setOffText("Off")
        self.force_sw.setOnText("On")
        self.runc.v.addWidget(self.start_btn)
        self.runc.v.addWidget(self.stop_btn)
        self.runc.v.addWidget(SettingRow("Force", "Run tasks even if the mission is already done", self.force_sw))
        self.hint = CaptionLabel("")
        self.hint.setWordWrap(True)
        self.runc.v.addWidget(self.hint)
        self.runc.v.addStretch(1)
        top.addWidget(self.runc, 2)
        lay.addLayout(top)

        # missions card (English meaning + the Japanese text the bot reads)
        self.mc = Card("Today's missions", FIF.CALENDAR)
        self.progress = QLabel()
        self.mc.head.addWidget(self.progress)
        self.refresh_btn = PushButton(FIF.SYNC, "Read from game")
        self.refresh_btn.clicked.connect(win.read_missions)
        self.mc.head.addWidget(self.refresh_btn)
        mg = QGridLayout()
        mg.setVerticalSpacing(8)
        mg.setHorizontalSpacing(12)
        self.mission_rows = {}
        for i, key in enumerate(["login", "stamina", "char", "kibo", "craft"]):
            en, jp = settings.MISSION_EN[key]
            ic = IconWidget(TASK_ICONS[key])
            ic.setFixedSize(18, 18)
            col = QVBoxLayout()
            col.setSpacing(0)
            col.addWidget(BodyLabel(en))
            jl = CaptionLabel(jp)
            jl.setTextColor(QColor(120, 120, 120), QColor(160, 160, 160))
            col.addWidget(jl)
            st = QLabel("—")
            mg.addWidget(ic, i, 0)
            mg.addLayout(col, i, 1)
            mg.addWidget(st, i, 2, Qt.AlignRight)
            self.mission_rows[key] = st
        mg.setColumnStretch(1, 1)
        self.mc.v.addLayout(mg)
        self.set_states({})
        lay.addWidget(self.mc)

        # log
        self.logc = Card("Log", FIF.DOCUMENT)
        clr = ToolButton(FIF.DELETE)
        clr.setToolTip("Clear")
        self.log = PlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMinimumHeight(240)
        self.log.setStyleSheet("font-family:Consolas,'MS Gothic',monospace;font-size:12px")
        clr.clicked.connect(self.log.clear)
        self.logc.head.addWidget(clr)
        self.logc.v.addWidget(self.log)
        lay.addWidget(self.logc)

    def set_status(self, text, color):
        self.status.setText(f"●  {text}")
        self.status.setStyleSheet(pill(text, color))

    def set_states(self, st):
        done = 0
        for key, lbl in self.mission_rows.items():
            state = st.get(key) if st else None
            if state is None:
                lbl.setText("—")
                lbl.setStyleSheet("color:#8a8a8a")
                continue
            name, color = STATE_STYLE.get(state, STATE_STYLE["unknown"])
            done += state in ("claimed", "claimable")
            lbl.setText(name)
            lbl.setStyleSheet(pill(name, color))
        if st:
            color = "#2e9e5b" if done == len(self.mission_rows) else "#d9822b"
            self.progress.setText(f"{done}/{len(self.mission_rows)} done")
            self.progress.setStyleSheet(pill("", color))
        else:
            self.progress.setText("not read yet")
            self.progress.setStyleSheet("color:#8a8a8a")


class TasksPage:
    def __init__(self, win):
        self.win = win
        self.widget, lay = page("tasks")
        lay.addWidget(TitleLabel("Tasks"))
        cap = CaptionLabel("Enabled tasks run in this order with “Start one-shot”. "
                           "Each card can also be run on its own. Tasks whose mission is already done are skipped "
                           "(unless Force is on).")
        cap.setWordWrap(True)
        lay.addWidget(cap)
        s = win.s
        self.switches = {}
        for key in settings.DEFAULTS["order"]:
            title, mission, desc = settings.TASK_INFO[key]
            card = Card(title, TASK_ICONS[key])
            sw = SwitchButton()
            sw.setChecked(bool(s["tasks"].get(key, True)))
            sw.checkedChanged.connect(lambda v, k=key: win.set_task(k, v))
            run1 = PushButton(FIF.PLAY, "Run only this")
            run1.clicked.connect(lambda _=False, k=key: win.start_run([k]))
            card.head.addWidget(run1)
            card.head.addWidget(sw)
            self.switches[key] = sw
            en = settings.MISSION_EN.get(key, (mission, mission))
            m = CaptionLabel(f"Mission: {en[0]}  ·  {mission}" if key in settings.MISSION_EN else f"Mission: {mission}")
            d = BodyLabel(desc)
            d.setWordWrap(True)
            card.v.addWidget(m)
            card.v.addWidget(d)
            if key == "stamina":
                runs = choice(range(1, 11), int(s["stamina_runs"]),
                              lambda v: win.set_value("stamina_runs", v), lambda v: f"{v} run{'s' if v > 1 else ''}")
                mult = ComboBox()
                mult.addItems(["×1  (30 原初の潮)", "×2  (60)", "×3  (90)"])
                mult.setCurrentIndex(int(s["chest_multiplier"]) - 1)
                mult.currentIndexChanged.connect(lambda i: win.set_value("chest_multiplier", i + 1))
                card.v.addWidget(SettingRow("Runs", "200 原初の潮 needs 3 runs at ×3, or 7 at ×1", runs))
                card.v.addWidget(SettingRow("Chest multiplier", "Rewards ×N for N× the stamina cost", mult))
            lay.addWidget(card)
        lay.addStretch(1)


class SettingsPage:
    def __init__(self, win):
        self.win = win
        self.widget, lay = page("settings")
        lay.addWidget(TitleLabel("Settings"))
        s = win.s

        look = Card("Appearance", FIF.PALETTE)
        theme = ComboBox()
        theme.addItems(["Follow system", "Light", "Dark"])
        keys = ["auto", "light", "dark"]
        theme.setCurrentIndex(keys.index(s.get("theme", "auto")) if s.get("theme") in keys else 0)
        theme.currentIndexChanged.connect(lambda i: win.set_theme(keys[i]))
        self.theme_box = theme
        look.v.addWidget(SettingRow("Theme", "Light, dark, or follow the Windows setting", theme))
        lay.addWidget(look)

        run = Card("Run behaviour", FIF.SPEED_HIGH)
        delay = choice([0, 1, 2, 3, 5, 10, 15, 30], int(s["start_delay"]),
                       lambda v: win.set_value("start_delay", v), lambda v: f"{v} s")
        att = choice(range(1, 6), int(s["max_attempts"]), lambda v: win.set_value("max_attempts", v))
        ver = SwitchButton()
        ver.setChecked(bool(s["verify_missions"]))
        ver.checkedChanged.connect(lambda v: win.set_value("verify_missions", v))
        hk = ComboBox()
        hk.addItems([f"F{i}" for i in range(5, 13)])
        hk.setCurrentText(s["stop_hotkey"])
        hk.currentTextChanged.connect(lambda v: win.set_value("stop_hotkey", v))
        run.v.addWidget(SettingRow("Start delay (s)", "Time to take your hands off before the bot starts", delay))
        run.v.addWidget(SettingRow("Attempts per task", "Retries a task when the mission list says it isn't done", att))
        run.v.addWidget(SettingRow("Verify with mission list",
                                   "Skip finished missions and confirm results in the game (recommended)", ver))
        run.v.addWidget(SettingRow("Stop hotkey", "Works while the game is focused", hk))
        lay.addWidget(run)

        det = Card("Detection & battle", FIF.ZOOM)
        thr = choice([0.70, 0.75, 0.78, 0.80, 0.82, 0.85, 0.88, 0.90], round(float(s["match_threshold"]), 2),
                     lambda v: win.set_value("match_threshold", v), lambda v: f"{v:.2f}")
        bt = choice([120, 180, 240, 300, 330, 360, 420, 600], int(s["battle_timeout"]),
                    lambda v: win.set_value("battle_timeout", v), lambda v: f"{v} s")
        dbg = SwitchButton()
        dbg.setChecked(bool(s["save_debug"]))
        dbg.checkedChanged.connect(lambda v: win.set_value("save_debug", v))
        det.v.addWidget(SettingRow("Match threshold", "Higher = stricter screen recognition (default 0.82)", thr))
        det.v.addWidget(SettingRow("Battle timeout (s)", "Give up a 結晶抽出 battle after this long", bt))
        det.v.addWidget(SettingRow("Save debug screenshots", "Writes the screen to debug\\ whenever a step fails", dbg))
        lay.addWidget(det)

        game = Card("Game", FIF.GAME)
        exe = LineEdit()
        exe.setText(s["game_exe"])
        exe.setMinimumWidth(240)
        exe.editingFinished.connect(lambda: win.set_value("game_exe", exe.text().strip() or "AzurPromiliaJP.exe"))
        game.v.addWidget(SettingRow("Game process", "Executable name of the game client", exe))
        req = CaptionLabel("Requirements: Japanese client · windowed 1600×900 (any 16:9 ≥1280 wide works) · "
                           "this app running as administrator · start runs from the open world.")
        req.setWordWrap(True)
        game.v.addWidget(req)
        lay.addWidget(game)

        reset = PushButton(FIF.HISTORY, "Restore defaults")
        reset.clicked.connect(win.restore_defaults)
        lay.addWidget(reset, 0, Qt.AlignLeft)
        lay.addStretch(1)


class ToolsPage:
    def __init__(self, win):
        self.win = win
        self.widget, lay = page("tools")
        lay.addWidget(TitleLabel("Tools"))
        upd = Card(f"Updates  ·  installed: {__version__}", FIF.UPDATE)
        self.update_btn = PushButton(FIF.SYNC, "Check for updates")
        self.update_btn.clicked.connect(lambda: win.check_updates(manual=True))
        upd.head.addWidget(self.update_btn)
        self.update_info = CaptionLabel(
            f"Releases: {updater.RELEASES_PAGE}" if updater.can_self_update()
            else "Running from source - update with git pull. (Installed builds update themselves.)")
        self.update_info.setWordWrap(True)
        self.update_bar = ProgressBar()
        self.update_bar.setVisible(False)
        upd.v.addWidget(self.update_info)
        upd.v.addWidget(self.update_bar)
        lay.addWidget(upd)
        items = [
            ("Template check", "Screenshot the game and list which screens/buttons are recognised.",
             FIF.SEARCH, win.template_check),
            ("Open debug folder", "Screenshots saved when something failed - attach these to bug reports.",
             FIF.FOLDER, lambda: win.open_path(config.DEBUG_DIR)),
            ("Open data folder", paths.DATA_DIR + "  (settings, log, debug)", FIF.FOLDER,
             lambda: win.open_path(paths.DATA_DIR)),
        ]
        if paths.DEV:   # need the recordings in captures/ - not shipped in releases
            items[:0] = [
                ("Self-test", "Check every template against the recorded captures (no game needed).",
                 FIF.CERTIFICATE, win.selftest),
                ("Route recorder", "Record a new route (clicks + frames) in a console window.",
                 FIF.VIDEO, win.open_recorder),
            ]
        for title, desc, icon, fn in items:
            c = Card(title, icon)
            b = PushButton("Open" if title.startswith("Open") else "Run")
            b.clicked.connect(fn)
            c.head.addWidget(b)
            d = CaptionLabel(desc)
            d.setWordWrap(True)
            c.v.addWidget(d)
            lay.addWidget(c)
        self.out = PlainTextEdit()
        self.out.setReadOnly(True)
        self.out.setMinimumHeight(200)
        self.out.setStyleSheet("font-family:Consolas,monospace;font-size:12px")
        lay.addWidget(self.out)
        lay.addStretch(1)


# --------------------------------------------------------------------------- main window
class MainWindow(FluentWindow):
    def __init__(self):
        super().__init__()
        self.s = settings.load()
        self.worker = None
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon(ICON_PNG))
        self.resize(1120, 860)

        self.bridge = LogBridge()
        self.bridge.line.connect(self.append_log)
        handler = QtLogHandler(self.bridge)
        log.addHandler(handler)
        log.setLevel(logging.INFO)
        fh = logging.FileHandler(paths.LOG, encoding="utf-8")
        fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        log.addHandler(fh)

        self.home = HomePage(self)
        self.tasks = TasksPage(self)
        self.settings_page = SettingsPage(self)
        self.tools = ToolsPage(self)
        self.addSubInterface(self.home.widget, FIF.HOME, "Daily")
        self.addSubInterface(self.tasks.widget, FIF.CHECKBOX, "Tasks")
        self.addSubInterface(self.tools.widget, FIF.DEVELOPER_TOOLS, "Tools")
        self.navigationInterface.addItem(routeKey="theme_toggle", icon=FIF.CONSTRACT, text="Light / dark",
                                         onClick=self.toggle_theme, selectable=False,
                                         tooltip="Switch light / dark theme",
                                         position=NavigationItemPosition.BOTTOM)
        self.addSubInterface(self.settings_page.widget, FIF.SETTING, "Settings", NavigationItemPosition.BOTTOM)
        self.update_hint()
        self.uworker = None
        self.pending_update = None
        QTimer.singleShot(300, self.startup_checks)
        QTimer.singleShot(1500, lambda: self.check_updates(manual=False))

    # ---- helpers
    def toast(self, kind, title, text=""):
        getattr(InfoBar, kind)(title=title, content=text, orient=Qt.Horizontal, isClosable=True,
                               position=InfoBarPosition.TOP_RIGHT, duration=4000, parent=self)

    def append_log(self, text, level):
        color = "#d64545" if level >= logging.ERROR else "#d9822b" if level >= logging.WARNING else None
        box = self.home.log
        if color:
            box.appendHtml(f'<span style="color:{color}">{text.replace("<", "&lt;")}</span>')
        else:
            box.appendPlainText(text)
        box.moveCursor(QTextCursor.End)

    def busy(self, running, label=""):
        for b in (self.home.start_btn, self.home.test_btn, self.home.refresh_btn):
            b.setEnabled(not running)
        self.home.stop_btn.setEnabled(running)
        if running:
            self.home.set_status(label, ACCENT)
        else:
            self.home.set_status("Idle", "#8a8a8a")

    def launch(self, label, fn, *args, on_done=None, **kw):
        if self.worker and self.worker.isRunning():
            self.toast("warning", "Busy", "Wait for the current job or press Stop.")
            return
        config.STOP.clear()        # Stop applies to the running job only, never to the next one
        self.worker = Worker(fn, *args, **kw)
        self.worker.done.connect(lambda r: (self.busy(False), on_done and on_done(r)))
        self.worker.failed.connect(self.job_failed)
        self.busy(True, label)
        self.worker.start()

    def job_failed(self, err):
        self.busy(False)
        if err.startswith("Stopped"):
            self.toast("warning", "Stopped", "The job was stopped.")
        else:
            self.toast("error", "Failed", err)

    def update_hint(self):
        on = [settings.TASK_INFO[k][0] for k in self.s["order"] if self.s["tasks"].get(k)]
        self.home.hint.setText("Will run: " + (" → ".join(on) if on else "nothing (enable tasks)") +
                               f"\nStop hotkey: {self.s['stop_hotkey']}")

    def startup_checks(self):
        if not is_admin():
            bar = InfoBar.warning(title="Not running as administrator",
                                  content="The game runs elevated, so the bot's input would be ignored.",
                                  orient=Qt.Horizontal, isClosable=True, position=InfoBarPosition.TOP,
                                  duration=-1, parent=self)
            btn = PushButton("Restart as admin")
            btn.clicked.connect(relaunch_as_admin)
            bar.addWidget(btn)

    # ---- settings
    def set_value(self, key, value):
        self.s[key] = value
        settings.save(self.s)
        self.update_hint()

    def set_task(self, key, on):
        self.s["tasks"][key] = bool(on)
        settings.save(self.s)
        self.update_hint()

    def set_theme(self, key):
        setTheme(THEMES.get(key, Theme.AUTO), save=False)
        self.s["theme"] = key
        settings.save(self.s)

    def toggle_theme(self):
        key = "light" if isDarkTheme() else "dark"
        self.set_theme(key)
        box = self.settings_page.theme_box
        box.blockSignals(True)
        box.setCurrentIndex(["auto", "light", "dark"].index(key))
        box.blockSignals(False)

    def restore_defaults(self):
        import copy
        settings.save(copy.deepcopy(settings.DEFAULTS))
        self.toast("success", "Defaults restored", "Restart the app to refresh all fields.")

    # ---- actions
    def test_connection(self):
        from . import runner

        def show(result):
            checks, frame = result
            for name, ok, detail in checks:
                if name in self.home.check_rows:
                    dot, det = self.home.check_rows[name]
                    dot.set(ok)
                    det.setText(detail)
            for name, (dot, det) in self.home.check_rows.items():
                if name not in [c[0] for c in checks]:
                    dot.set(None)
                    det.setText("skipped")
            if frame is not None:
                h, w = frame.shape[:2]
                img = QImage(frame.data, w, h, frame.strides[0], QImage.Format_BGR888).copy()
                self.home.preview.setPixmap(QPixmap.fromImage(img).scaledToWidth(
                    max(320, self.home.preview.width() - 4), Qt.SmoothTransformation))
            bad = [c[0] for c in checks if not c[1] and c[0] != "Open world HUD"]
            if bad:
                self.toast("error", "Connection problems", ", ".join(bad))
            else:
                self.toast("success", "Connected", "Game found and captured.")
        self.launch("Testing…", runner.test_connection, on_done=show)

    def read_missions(self):
        from . import runner
        self.launch("Reading missions…", runner.read_missions,
                    on_done=lambda st: (self.home.set_states(st), self.toast("success", "Missions read")))

    def start_run(self, only):
        from . import runner
        todo = only or [k for k in self.s["order"] if self.s["tasks"].get(k)]
        if not todo:
            self.toast("warning", "Nothing to run", "Enable at least one task.")
            return
        force = self.home.force_sw.isChecked()
        delay = int(self.s["start_delay"])
        self.switchTo(self.home.widget)
        log.info("starting %s in %d s (force=%s) - hands off mouse/keyboard; stop with %s",
                 todo, delay, force, self.s["stop_hotkey"])
        config.STOP.clear()
        bridge = self.bridge

        def job():
            import time
            for _ in range(delay * 10):
                if config.STOP.is_set():
                    return {"stopped": "before start"}, {}
                time.sleep(0.1)
            return runner.run(todo, self.s, force=force,
                              on_states=lambda st: self.worker.states.emit(st))

        def finished(result):
            results, final = result
            if final:
                self.home.set_states(final)
            failed = {k: v for k, v in results.items() if "FAIL" in str(v) or k in ("preflight", "error")}
            if "stopped" in results:
                self.toast("warning", "Stopped")
            elif failed:
                self.toast("error", "Finished with problems", "; ".join(f"{k}: {v}" for k, v in failed.items()))
            else:
                self.toast("success", "Done", "All selected tasks finished.")
        self.launch("Running…", job, on_done=finished)
        self.worker.states.connect(self.home.set_states)

    def stop_run(self):
        config.STOP.set()
        log.warning("stop requested")

    def selftest(self):
        self.run_script([sys.executable, os.path.join(paths.TOOLS, "selftest.py")])

    def template_check(self):
        from . import runner

        def check():
            checks, frame = runner.test_connection()
            if frame is None:
                return "no frame: " + "; ".join(d for _, ok, d in checks if not ok)
            from .vision import Templates
            t = Templates()
            lines = [f"{n:18s} {t.find(frame, n)}" for n in sorted(t.img)]
            return "\n".join(lines)
        self.launch("Checking templates…", check, on_done=lambda txt: self.tools.out.setPlainText(txt))

    def run_script(self, cmd):
        self.tools.out.setPlainText("running…")

        def job():
            r = subprocess.run(cmd, cwd=paths.APP_DIR, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return r.stdout + r.stderr
        self.launch("Running tool…", job, on_done=lambda txt: self.tools.out.setPlainText(txt))

    def open_recorder(self):
        flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
        subprocess.Popen([sys.executable, os.path.join(paths.TOOLS, "recorder.py")],
                         cwd=paths.APP_DIR, creationflags=flags)

    def open_path(self, path):
        os.makedirs(path, exist_ok=True)
        if hasattr(os, "startfile"):
            os.startfile(path)

    # ---- updates
    def check_updates(self, manual):
        if self.uworker and self.uworker.isRunning():
            return
        self.uworker = Worker(updater.check)

        def got(info):
            if not info:
                if manual:
                    self.toast("success", "Up to date", f"np-ap {__version__} is the latest release.")
                return
            self.pending_update = info
            self.tools.update_info.setText(f"Update available: {info['version']}  (installed {__version__})")
            bar = InfoBar.info(title=f"Update {info['version']} available", content=f"installed: {__version__}",
                               orient=Qt.Horizontal, isClosable=True, position=InfoBarPosition.BOTTOM,
                               duration=-1, parent=self)
            b = PushButton("Update now" if updater.can_self_update() and info["url"] else "Open releases")
            b.clicked.connect(lambda: (bar.close(), self.apply_update(info)))
            bar.addWidget(b)

        def err(e):
            log.info("update check failed: %s", e)
            if manual:
                self.toast("warning", "Could not check for updates", e)
        self.uworker.done.connect(got)
        self.uworker.failed.connect(err)
        self.uworker.start()

    def apply_update(self, info):
        import webbrowser
        if not (updater.can_self_update() and info.get("url")):
            webbrowser.open(info["page"])
            return
        if self.worker and self.worker.isRunning():
            self.toast("warning", "Bot is running", "Stop the run first, then update.")
            return
        notes = info["notes"][:800] or "(no release notes)"
        box = MessageBox(f"Update to {info['version']}?",
                         f"{notes}\n\nThe app will close, install the update and start again. "
                         "Your settings are kept.", self)
        if not box.exec():
            return
        self.tools.update_bar.setVisible(True)
        self.tools.update_btn.setEnabled(False)
        self.uworker = Worker(updater.download, info,
                              progress=lambda d, t: self.uworker.states.emit({"d": d, "t": t}))
        self.uworker.states.connect(lambda p: self.tools.update_bar.setValue(int(100 * p["d"] / max(p["t"], 1))))

        def downloaded(path):
            updater.install(path)
            QApplication.quit()

        def failed(e):
            self.tools.update_bar.setVisible(False)
            self.tools.update_btn.setEnabled(True)
            self.toast("error", "Update failed", e)
        self.uworker.done.connect(downloaded)
        self.uworker.failed.connect(failed)
        self.switchTo(self.tools.widget)
        self.uworker.start()

    def closeEvent(self, e):
        config.STOP.set()
        if self.worker and self.worker.isRunning():
            self.worker.wait(3000)
        super().closeEvent(e)


def main():
    os.chdir(paths.DATA_DIR)
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass
    try:   # own taskbar icon/group instead of python's
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("np-ap.auto-daily")
    except Exception:
        pass
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(ICON_PNG))
    setThemeColor(ACCENT, save=False)
    setTheme(THEMES.get(settings.load().get("theme", "auto"), Theme.AUTO), save=False)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
