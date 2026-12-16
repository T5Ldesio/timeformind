"""Qt widgets: tray icon painter, floating countdown, control window."""

from __future__ import annotations

from pathlib import Path

from PyQt5.QtCore import QEvent, QPoint, QRectF, Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap
from PyQt5.QtWidgets import (
    QApplication, QButtonGroup, QCheckBox, QHBoxLayout, QLabel, QLayout, QPushButton, QSlider,
    QSpinBox, QVBoxLayout, QWidget,
)

from . import __version__
from .config import APP_NAME, CUSTOM, PRESETS

ACCENT = QColor("#7fb8a4")
DIM = QColor("#3b4a45")


def fmt(seconds: float) -> str:
    s = max(0, int(round(seconds)))
    h, rem = divmod(s, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def tray_icon(progress: float | None, label: str = "") -> QIcon:
    """Idle: the brain/hourglass tray icon. Running: a progress ring with the
    time left, which is easier to read at tray sizes."""
    if progress is None:
        icon = QIcon(str(TRAY_IDLE_FILE))
        if not icon.pixmap(22, 22).isNull():
            return icon
    size = 64
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    rect = QRectF(5, 5, size - 10, size - 10)
    if progress is None:
        p.setPen(QPen(ACCENT, 6))
        p.drawEllipse(rect)
        p.setBrush(ACCENT)
        p.setPen(Qt.NoPen)
        p.drawEllipse(QRectF(24, 24, 16, 16))
    else:
        p.setPen(QPen(DIM, 7))
        p.drawEllipse(rect)
        p.setPen(QPen(ACCENT, 7, cap=Qt.RoundCap))
        p.drawArc(rect, 90 * 16, int(-360 * 16 * (1 - progress)))
        if label:
            f = QFont("Sans", 26 if len(label) <= 2 else 19, QFont.Bold)
            p.setFont(f)
            p.setPen(QColor("white"))
            p.drawText(pm.rect(), Qt.AlignCenter, label)
    p.end()
    return QIcon(pm)


ASSETS = Path(__file__).resolve().parent / "assets"
ICON_FILE = ASSETS / "time-for-mind.svg"
TRAY_IDLE_FILE = ASSETS / "tray-idle.svg"


def app_icon() -> QIcon:
    """Full application icon (menu, dock, taskbar, window)."""
    icon = QIcon(str(ICON_FILE))
    return icon if not icon.pixmap(32, 32).isNull() else tray_icon(None)


class FloatingTimer(QWidget):
    """Tiny frameless always-on-top countdown. Drag to move."""

    pause_clicked = pyqtSignal()
    stop_clicked = pyqtSignal()
    moved = pyqtSignal(int, int)
    clicked = pyqtSignal()           # click without dragging

    def __init__(self) -> None:
        # Bypass the window manager (override-redirect) instead of using
        # Qt.Tool: Qt marks tool windows as transient for the whole app, so
        # xfwm4 hid the countdown whenever the control panel was minimized.
        # Unmanaged, it stays visible on every workspace and has no taskbar entry.
        super().__init__(None, Qt.Window | Qt.FramelessWindowHint
                         | Qt.WindowStaysOnTopHint
                         | Qt.X11BypassWindowManagerHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        # unmanaged windows don't get "always on top" from the window manager,
        # so re-raise periodically in case another window was raised above it
        self._raiser = QTimer(self)
        self._raiser.setInterval(1000)
        self._raiser.timeout.connect(self.raise_)
        self.setWindowTitle(APP_NAME)
        self._drag: QPoint | None = None
        self._press_pos: QPoint | None = None

        self.time = QLabel("00:00")
        self.time.setStyleSheet("color:white; font: bold 20px 'Sans';")
        self.btn_pause = self._mini_btn("⏸", "Pause / resume")
        self.btn_stop = self._mini_btn("■", "Stop")
        self.btn_pause.clicked.connect(self.pause_clicked)
        self.btn_stop.clicked.connect(self.stop_clicked)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 6, 8, 6)
        lay.setSpacing(6)
        lay.addWidget(self.time)
        lay.addWidget(self.btn_pause)
        lay.addWidget(self.btn_stop)
        self.progress = 0.0

    def _mini_btn(self, text: str, tip: str) -> QPushButton:
        b = QPushButton(text)
        b.setToolTip(tip)
        b.setFixedSize(24, 24)
        b.setFocusPolicy(Qt.NoFocus)
        b.setStyleSheet(
            "QPushButton{color:white;background:rgba(255,255,255,30);border:none;"
            "border-radius:12px;font-size:11px}"
            "QPushButton:hover{background:rgba(255,255,255,70)}")
        return b

    def update_state(self, remaining: float, progress: float, paused: bool) -> None:
        self.time.setText(fmt(remaining))
        self.btn_pause.setText("▶" if paused else "⏸")
        self.progress = progress
        self.update()

    def showEvent(self, e) -> None:
        super().showEvent(e)
        self.raise_()
        self._raiser.start()

    def hideEvent(self, e) -> None:
        self._raiser.stop()
        super().hideEvent(e)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(30, 38, 36, 225))
        p.drawRoundedRect(r, 14, 14)
        # progress bar along the bottom edge
        p.setBrush(ACCENT)
        w = (r.width() - 24) * (1 - self.progress)
        p.drawRoundedRect(QRectF(r.left() + 12, r.bottom() - 4, w, 2), 1, 1)

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.LeftButton:
            self._drag = e.globalPos() - self.frameGeometry().topLeft()
            self._press_pos = e.globalPos()

    def mouseMoveEvent(self, e) -> None:
        if self._drag is not None and e.buttons() & Qt.LeftButton:
            self.move(e.globalPos() - self._drag)

    def mouseReleaseEvent(self, e) -> None:
        if self._drag is None:
            return
        self._drag = None
        moved = (e.globalPos() - self._press_pos).manhattanLength()
        if moved < QApplication.startDragDistance():
            self.clicked.emit()
        else:
            self.moved.emit(self.x(), self.y())


class ControlWindow(QWidget):
    """Main window opened from the tray: pick duration, start/stop."""

    start_requested = pyqtSignal(str, int)   # choice, minutes
    pause_requested = pyqtSignal()
    stop_requested = pyqtSignal()
    volume_changed = pyqtSignal(int)
    fade_changed = pyqtSignal(int)
    floating_toggled = pyqtSignal(bool)
    autostart_toggled = pyqtSignal(bool)

    def __init__(self) -> None:
        # title bar with minimize and close only (no maximize)
        super().__init__(None, Qt.Window | Qt.CustomizeWindowHint
                         | Qt.WindowTitleHint | Qt.WindowMinimizeButtonHint
                         | Qt.WindowCloseButtonHint)
        self.setWindowTitle(f"{APP_NAME} {__version__}")
        self.setWindowIcon(app_icon())
        self.setMinimumWidth(320)

        title = QLabel(APP_NAME)
        title.setStyleSheet("font: bold 16px 'Sans';")
        self.status = QLabel("Choose a duration")
        self.status.setStyleSheet("font: 28px 'Sans';")
        self.status.setAlignment(Qt.AlignCenter)

        # duration choices
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        row = QHBoxLayout()
        self.choice_btns: dict[str, QPushButton] = {}
        for m in PRESETS:
            self._add_choice(row, str(m), f"{m} min")
        self._add_choice(row, CUSTOM, "Custom")
        self.custom = QSpinBox()
        self.custom.setRange(1, 480)
        self.custom.setSuffix(" min")
        self.custom.valueChanged.connect(
            lambda _v: self.choice_btns[CUSTOM].setChecked(True))
        custom_row = QHBoxLayout()
        custom_row.addWidget(QLabel("Custom:"))
        custom_row.addWidget(self.custom, 1)

        self.btn_start = QPushButton("Start")
        self.btn_start.setDefault(True)
        self.btn_pause = QPushButton("Pause")
        self.btn_stop = QPushButton("Stop")
        self.btn_start.clicked.connect(self._emit_start)
        self.btn_pause.clicked.connect(self.pause_requested)
        self.btn_stop.clicked.connect(self.stop_requested)
        actions = QHBoxLayout()
        for b in (self.btn_start, self.btn_pause, self.btn_stop):
            actions.addWidget(b)

        # settings
        self.volume = QSlider(Qt.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.valueChanged.connect(self.volume_changed)
        vol_row = QHBoxLayout()
        vol_row.addWidget(QLabel("Volume"))
        vol_row.addWidget(self.volume, 1)

        self.fade = QSpinBox()
        self.fade.setRange(0, 600)
        self.fade.setSuffix(" s")
        self.fade.valueChanged.connect(self.fade_changed)
        fade_row = QHBoxLayout()
        fade_row.addWidget(QLabel("Final fade-out"))
        fade_row.addWidget(self.fade, 1)

        self.chk_floating = QCheckBox("Show floating countdown")
        self.chk_floating.toggled.connect(self.floating_toggled)
        self.chk_autostart = QCheckBox("Start on login")
        self.chk_autostart.toggled.connect(self.autostart_toggled)

        self.audio_warning = QLabel()
        self.audio_warning.setWordWrap(True)
        self.audio_warning.setStyleSheet("color:#d08770;")
        self.audio_warning.hide()

        lay = QVBoxLayout(self)
        lay.addWidget(title)
        lay.addWidget(self.status)
        lay.addLayout(row)
        lay.addLayout(custom_row)
        lay.addLayout(actions)
        lay.addSpacing(8)
        lay.addLayout(vol_row)
        lay.addLayout(fade_row)
        lay.addWidget(self.chk_floating)
        lay.addWidget(self.chk_autostart)
        lay.addWidget(self.audio_warning)
        # fixed size: the window manager won't offer maximize/resize either
        lay.setSizeConstraint(QLayout.SetFixedSize)

    def _add_choice(self, row: QHBoxLayout, key: str, text: str) -> None:
        b = QPushButton(text)
        b.setCheckable(True)
        self.group.addButton(b)
        self.choice_btns[key] = b
        row.addWidget(b)

    def selected_choice(self) -> str:
        for k, b in self.choice_btns.items():
            if b.isChecked():
                return k
        return "10"

    def _emit_start(self) -> None:
        choice = self.selected_choice()
        minutes = self.custom.value() if choice == CUSTOM else int(choice)
        self.start_requested.emit(choice, minutes)

    def set_choice(self, choice: str, custom_minutes: int) -> None:
        self.custom.blockSignals(True)
        self.custom.setValue(custom_minutes)
        self.custom.blockSignals(False)
        self.choice_btns.get(choice, self.choice_btns["10"]).setChecked(True)

    def set_running(self, running: bool, paused: bool, text: str) -> None:
        self.status.setText(text)
        self.btn_pause.setEnabled(running)
        self.btn_stop.setEnabled(running)
        self.btn_pause.setText("Resume" if paused else "Pause")
        self.btn_start.setText("Restart" if running else "Start")

    def changeEvent(self, e) -> None:
        # minimizing sends the panel to the tray instead of the taskbar
        if e.type() == QEvent.WindowStateChange and self.isMinimized():
            QTimer.singleShot(0, self._hide_to_tray)
        super().changeEvent(e)

    def _hide_to_tray(self) -> None:
        # Only hide. Clearing the minimized state here would make Qt re-map the
        # X11 window while the widget is hidden, leaving an empty, unpainted
        # window in the taskbar. showNormal() restores the state when reopened.
        self.hide()

    def closeEvent(self, e) -> None:
        # closing only hides: the app lives in the tray
        e.ignore()
        self.hide()
