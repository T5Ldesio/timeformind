"""Time for mind — meditation timer living in the system tray."""

from __future__ import annotations

import math
import os
import shutil
import signal
import sys
import time

from PyQt5.QtCore import QTimer
from PyQt5.QtGui import QCursor
from PyQt5.QtNetwork import QLocalServer, QLocalSocket
from PyQt5.QtWidgets import (
    QAction, QActionGroup, QApplication, QInputDialog, QMenu, QMessageBox,
    QSystemTrayIcon,
)

from . import __version__, autostart
from .audio import MusicPlayer
from .config import APP_ID, APP_NAME, CUSTOM, DATA_DIR, PRESETS, Settings
from .widgets import ControlWindow, FloatingTimer, app_icon, fmt, tray_icon

TICK_MS = 200
SOCKET_NAME = f"{APP_ID}-{os.getuid()}"


class TimerApp:
    def __init__(self, app: QApplication) -> None:
        self.app = app
        self.s = Settings.load()
        self.player = MusicPlayer()

        self.total = 0.0
        self.end_at: float | None = None      # monotonic deadline while running
        self.paused_left: float | None = None # remaining seconds while paused
        self._icon_key = None

        self.window = ControlWindow()
        self.floating = FloatingTimer()
        self.tray = QSystemTrayIcon(tray_icon(None))
        self._build_menu()
        self._wire()
        self._load_into_ui()

        self.ticker = QTimer()
        self.ticker.setInterval(TICK_MS)
        self.ticker.timeout.connect(self._tick)

        self.tray.setToolTip(APP_NAME)
        self.tray.show()
        self._refresh()

    # ------------------------------------------------------------------ UI
    def _build_menu(self) -> None:
        m = QMenu()
        head = m.addAction(f"{APP_NAME} {__version__}")
        head.setEnabled(False)
        m.addSeparator()

        self.choice_group = QActionGroup(m)
        self.choice_actions: dict[str, QAction] = {}
        for minutes in PRESETS:
            a = m.addAction(f"Start {minutes} min")
            a.setCheckable(True)
            a.triggered.connect(lambda _c=False, k=str(minutes): self.start(k, int(k)))
            self.choice_group.addAction(a)
            self.choice_actions[str(minutes)] = a
        a = m.addAction("Start custom…")
        a.setCheckable(True)
        a.triggered.connect(self._ask_custom)
        self.choice_group.addAction(a)
        self.choice_actions[CUSTOM] = a
        m.addSeparator()

        self.act_pause = m.addAction("Pause", self.toggle_pause)
        self.act_stop = m.addAction("Stop", self.stop)
        m.addSeparator()
        m.addAction("Open panel…", self.show_window)
        self.act_floating = m.addAction("Floating countdown")
        self.act_floating.setCheckable(True)
        self.act_floating.toggled.connect(self._set_floating)
        self.act_autostart = m.addAction("Start on login")
        self.act_autostart.setCheckable(True)
        self.act_autostart.toggled.connect(self._set_autostart)
        m.addSeparator()
        m.addAction("Quit", self.quit)
        self.menu = m
        self.tray.setContextMenu(m)

    def _wire(self) -> None:
        self.tray.activated.connect(self._on_tray_activated)
        w = self.window
        w.start_requested.connect(self.start)
        w.pause_requested.connect(self.toggle_pause)
        w.stop_requested.connect(self.stop)
        w.volume_changed.connect(self._set_volume)
        w.fade_changed.connect(self._set_fade)
        w.floating_toggled.connect(self._set_floating)
        w.autostart_toggled.connect(self._set_autostart)
        f = self.floating
        f.pause_clicked.connect(self.toggle_pause)
        f.stop_clicked.connect(self.stop)
        f.moved.connect(self._remember_pos)
        f.clicked.connect(self.toggle_window)

    def _load_into_ui(self) -> None:
        s = self.s
        self.window.set_choice(s.last_choice, s.custom_minutes)
        self.window.volume.setValue(s.volume)
        self.window.fade.setValue(s.fade_seconds)
        self._sync_checks(s.show_floating, autostart.is_enabled())
        self._update_custom_label()
        self.choice_actions.get(s.last_choice, self.choice_actions["10"]).setChecked(True)
        self._check_audio()

    def _sync_checks(self, floating: bool, auto: bool) -> None:
        for widget, value in ((self.act_floating, floating),
                              (self.window.chk_floating, floating),
                              (self.act_autostart, auto),
                              (self.window.chk_autostart, auto)):
            widget.blockSignals(True)
            widget.setChecked(value)
            widget.blockSignals(False)

    def _update_custom_label(self) -> None:
        self.choice_actions[CUSTOM].setText(
            f"Start custom ({self.s.custom_minutes} min)…")

    def _check_audio(self) -> None:
        missing = [t for t in ("ffmpeg", "pacat") if not shutil.which(t)]
        msg = ""
        if missing:
            msg = f"Missing audio tools: {', '.join(missing)}."
        elif self.s.resolve_audio() is None:
            msg = (f"No music found in {DATA_DIR}. Run scripts/fetch_audio.sh "
                   "or copy a file named music.opus / music.mp3 there.")
        self.window.audio_warning.setText(msg)
        self.window.audio_warning.setVisible(bool(msg))

    def _on_tray_activated(self, reason) -> None:
        # Left click (Trigger) intentionally does nothing; the panel is opened
        # from the tray menu ("Open panel…") or by clicking the floating countdown.
        if reason == QSystemTrayIcon.MiddleClick and self.running:
            self.toggle_pause()

    def toggle_window(self) -> None:
        if self.window.isVisible():
            self.window.hide()
        else:
            self.show_window()

    def show_window(self) -> None:
        self._check_audio()
        self.window.showNormal()
        self.window.raise_()
        self.window.activateWindow()

    def _ask_custom(self) -> None:
        minutes, ok = QInputDialog.getInt(
            None, APP_NAME, "Duration (minutes):", self.s.custom_minutes, 1, 480)
        if ok:
            self.start(CUSTOM, minutes)
        else:  # restore the previous check mark
            self.choice_actions.get(self.s.last_choice, self.choice_actions["10"]).setChecked(True)

    # ------------------------------------------------------------- settings
    def _set_volume(self, v: int) -> None:
        self.s.volume = v
        self.s.save()
        self._apply_gain()

    def _set_fade(self, v: int) -> None:
        self.s.fade_seconds = v
        self.s.save()

    def _set_floating(self, on: bool) -> None:
        self.s.show_floating = on
        self.s.save()
        self._sync_checks(on, self.act_autostart.isChecked())
        self._refresh()

    def _set_autostart(self, on: bool) -> None:
        try:
            autostart.set_enabled(on)
        except OSError as e:
            QMessageBox.warning(None, APP_NAME, f"Could not change the autostart setting:\n{e}")
        self._sync_checks(self.s.show_floating, autostart.is_enabled())

    def _remember_pos(self, x: int, y: int) -> None:
        self.s.floating_pos = [x, y]
        self.s.save()

    # ---------------------------------------------------------------- timer
    @property
    def running(self) -> bool:
        return self.end_at is not None or self.paused_left is not None

    @property
    def paused(self) -> bool:
        return self.paused_left is not None

    def remaining(self) -> float:
        if self.paused_left is not None:
            return self.paused_left
        if self.end_at is not None:
            return max(0.0, self.end_at - time.monotonic())
        return 0.0

    def start(self, choice: str, minutes: int) -> None:
        self.s.last_choice = choice
        if choice == CUSTOM:
            self.s.custom_minutes = minutes
        self.s.save()
        self.window.set_choice(choice, self.s.custom_minutes)
        self.choice_actions[choice].setChecked(True)
        self._update_custom_label()

        self.player.stop()
        self.total = minutes * 60.0
        self.end_at = time.monotonic() + self.total
        self.paused_left = None
        audio = self.s.resolve_audio()
        if audio and shutil.which("ffmpeg") and shutil.which("pacat"):
            self.player.start(audio, gain=0.0)
            self._apply_gain()
        else:
            self._check_audio()
        if self.s.show_floating:
            self._place_floating()
        self.ticker.start()
        self._refresh()

    def toggle_pause(self) -> None:
        if not self.running:
            return
        if self.paused:
            self.end_at = time.monotonic() + self.paused_left
            self.paused_left = None
            self.player.resume()
            self.ticker.start()
        else:
            self.paused_left = self.remaining()
            self.end_at = None
            self.player.pause()
        self._refresh()

    def stop(self) -> None:
        self.ticker.stop()
        self.player.stop()
        self.end_at = self.paused_left = None
        self._refresh()

    def _finish(self) -> None:
        self.stop()
        self.tray.showMessage(APP_NAME, "Session complete. 🙏",
                              QSystemTrayIcon.Information, 8000)

    def _gain(self) -> float:
        base = self.s.volume / 100.0
        rem = self.remaining()
        elapsed = self.total - rem
        fi = 1.0
        if self.s.fade_in_seconds > 0:
            fi = min(1.0, elapsed / self.s.fade_in_seconds)
        fo = 1.0
        fade = min(float(self.s.fade_seconds), self.total * 0.5)
        if fade > 0:
            fo = min(1.0, rem / fade)
        # squared curve sounds more natural than a linear volume ramp
        return base * (fi * fo) ** 2

    def _apply_gain(self) -> None:
        if self.player.active:
            self.player.set_gain(self._gain())

    def _tick(self) -> None:
        if self.paused:
            return
        if self.remaining() <= 0:
            self._finish()
            return
        self._apply_gain()
        self._refresh()

    # ------------------------------------------------------------- display
    def _place_floating(self) -> None:
        f = self.floating
        f.adjustSize()
        if self.s.floating_pos:
            f.move(*self.s.floating_pos)
        else:
            geo = QApplication.primaryScreen().availableGeometry()
            f.move(geo.right() - f.width() - 24, geo.top() + 24)

    def _refresh(self) -> None:
        running, paused = self.running, self.paused
        rem = self.remaining()
        progress = 1 - rem / self.total if running and self.total else 0.0

        self.act_pause.setEnabled(running)
        self.act_stop.setEnabled(running)
        self.act_pause.setText("Resume" if paused else "Pause")

        if running:
            label = str(int(rem)) if rem < 60 else str(math.ceil(rem / 60))
            key = (label, round(progress * 48))
            text = fmt(rem) + ("  (paused)" if paused else "")
            self.tray.setToolTip(f"{APP_NAME} — {text}")
            self.window.set_running(True, paused, text)
            if self.s.show_floating:
                self.floating.update_state(rem, progress, paused)
                if not self.floating.isVisible():
                    self._place_floating()
                    self.floating.show()
            else:
                self.floating.hide()
        else:
            label, key = "", None
            self.tray.setToolTip(APP_NAME)
            self.window.set_running(False, False, "Choose a duration")
            self.floating.hide()

        if key != self._icon_key:
            self._icon_key = key
            self.tray.setIcon(tray_icon(progress if running else None, label))

    def quit(self) -> None:
        self.player.stop()
        self.app.quit()


def main() -> int:
    if "--version" in sys.argv:
        print(f"{APP_ID} {__version__}")
        return 0
    if "--help" in sys.argv or "-h" in sys.argv:
        print(f"usage: {APP_ID} [--show] [--version]\n\n"
              "  --show     open the control panel on start\n"
              "  --version  print the version and exit")
        return 0

    # argv[0] becomes the X11 WM_CLASS instance name; use the app id so the
    # taskbar/dock match the window with time-for-mind.desktop and its icon
    app = QApplication([APP_ID] + sys.argv[1:])
    app.setDesktopFileName(APP_ID)
    app.setWindowIcon(app_icon())
    app.setApplicationVersion(__version__)
    app.setApplicationName(APP_ID)
    app.setQuitOnLastWindowClosed(False)

    # single instance: a second launch just opens the panel of the first one
    sock = QLocalSocket()
    sock.connectToServer(SOCKET_NAME)
    if sock.waitForConnected(300):
        sock.write(b"show")
        sock.flush()
        sock.waitForBytesWritten(300)
        return 0
    QLocalServer.removeServer(SOCKET_NAME)
    server = QLocalServer()
    server.listen(SOCKET_NAME)

    # the tray may not be ready yet right after login (autostart)
    for _ in range(30):
        if QSystemTrayIcon.isSystemTrayAvailable():
            break
        time.sleep(1)

    timer_app = TimerApp(app)

    def on_connection() -> None:
        conn = server.nextPendingConnection()
        if conn:
            conn.readyRead.connect(timer_app.show_window)

    server.newConnection.connect(on_connection)

    signal.signal(signal.SIGINT, lambda *_: timer_app.quit())
    signal.signal(signal.SIGTERM, lambda *_: timer_app.quit())
    # let Python handle signals while Qt's loop runs
    keepalive = QTimer()
    keepalive.timeout.connect(lambda: None)
    keepalive.start(500)

    if "--show" in sys.argv or not QSystemTrayIcon.isSystemTrayAvailable():
        timer_app.show_window()
    return app.exec_()
