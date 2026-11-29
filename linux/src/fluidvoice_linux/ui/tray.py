"""System tray icon with quick provider switcher and status indicator."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QActionGroup, QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from fluidvoice_linux import APP_NAME
from fluidvoice_linux.config import AppConfig
from fluidvoice_linux.ui.settings_window import STT_PROVIDERS


def make_status_icon(color_hex: str) -> QIcon:
    """Render a crisp programmatic tray icon without external image assets."""
    pm = QPixmap(64, 64)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(color_hex))
    painter.drawEllipse(6, 6, 52, 52)

    # Stylized waveform bars
    painter.setBrush(QColor("#ffffff"))
    bars = [(20, 24, 5, 16), (29, 16, 6, 32), (39, 22, 5, 20)]
    for x, y, w, h in bars:
        painter.drawRoundedRect(x, y, w, h, 2, 2)
    painter.end()
    return QIcon(pm)


class TrayController:
    def __init__(
        self,
        config: AppConfig,
        on_open_settings: Callable[[], None],
        on_open_history: Callable[[], None],
        on_switch_stt: Callable[[str], None],
        on_toggle_cleanup: Callable[[bool], None],
        on_quit: Callable[[], None],
    ) -> None:
        self._icons = {
            "idle": make_status_icon("#2563eb"),
            "recording": make_status_icon("#ef4444"),
            "working": make_status_icon("#a855f7"),
            "error": make_status_icon("#f59e0b"),
        }
        self._tray = QSystemTrayIcon(self._icons["idle"])
        self._tray.setToolTip(f"{APP_NAME} — Ready")

        self._menu = QMenu()
        self._status_action = QAction("Ready", self._menu)
        self._status_action.setEnabled(False)
        self._menu.addAction(self._status_action)
        self._menu.addSeparator()

        # Quick STT provider submenu
        self._stt_menu = self._menu.addMenu("STT Engine")
        self._stt_group = QActionGroup(self._menu)
        self._stt_group.setExclusive(True)
        self._stt_actions: dict[str, QAction] = {}
        for pid, label in STT_PROVIDERS:
            act = QAction(label, self._stt_menu)
            act.setCheckable(True)
            act.triggered.connect(lambda _=False, p=pid: on_switch_stt(p))
            self._stt_group.addAction(act)
            self._stt_menu.addAction(act)
            self._stt_actions[pid] = act

        self._cleanup_action = QAction("AI Text Cleanup", self._menu)
        self._cleanup_action.setCheckable(True)
        self._cleanup_action.toggled.connect(on_toggle_cleanup)
        self._menu.addAction(self._cleanup_action)

        self._menu.addSeparator()
        settings_act = QAction("Settings...", self._menu)
        settings_act.triggered.connect(on_open_settings)
        self._menu.addAction(settings_act)

        history_act = QAction("Dictation History...", self._menu)
        history_act.triggered.connect(on_open_history)
        self._menu.addAction(history_act)

        self._menu.addSeparator()
        quit_act = QAction("Quit", self._menu)
        quit_act.triggered.connect(on_quit)
        self._menu.addAction(quit_act)

        self._tray.setContextMenu(self._menu)
        self._tray.activated.connect(
            lambda reason: on_open_settings() if reason == QSystemTrayIcon.ActivationReason.Trigger else None
        )
        self.sync_config(config)

    def show(self) -> None:
        self._tray.show()

    def hide(self) -> None:
        self._tray.hide()

    def sync_config(self, config: AppConfig) -> None:
        act = self._stt_actions.get(config.stt.active_provider)
        if act is not None:
            act.setChecked(True)
        self._cleanup_action.blockSignals(True)
        self._cleanup_action.setChecked(config.cleanup.enabled)
        self._cleanup_action.blockSignals(False)

    def set_state(self, state: str, text: str) -> None:
        icon_key = state if state in self._icons else "idle"
        self._tray.setIcon(self._icons[icon_key])
        self._status_action.setText(text)
        self._tray.setToolTip(f"{APP_NAME} — {text}")
