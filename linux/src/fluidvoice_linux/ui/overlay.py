"""Translucent floating recording/status pill overlay inspired by FluidVoice."""

from __future__ import annotations

from collections import deque

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QApplication, QWidget


class FloatingOverlay(QWidget):
    """Compact always-on-top pill showing live waveform and dictation state."""

    def __init__(self, position: str = "bottom") -> None:
        super().__init__()
        self._position = position
        self._state = "idle"  # idle | recording | transcribing | cleaning | done | error
        self._label = ""
        self._levels: deque[float] = deque([0.08] * 14, maxlen=14)
        self._pulse_phase = 0.0

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setFixedSize(290, 48)

        self._anim_timer = QTimer(self)
        self._anim_timer.setInterval(45)
        self._anim_timer.timeout.connect(self._tick)

        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.hide_overlay)

    def set_position(self, position: str) -> None:
        self._position = position
        if self.isVisible():
            self._reposition()

    def _reposition(self) -> None:
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        geo = screen.availableGeometry()
        x = geo.x() + (geo.width() - self.width()) // 2
        if self._position == "top":
            y = geo.y() + 28
        else:
            y = geo.y() + geo.height() - self.height() - 36
        self.move(x, y)

    def push_level(self, level: float) -> None:
        self._levels.append(max(0.08, min(1.0, level)))
        self.update()

    def show_state(self, state: str, label: str, auto_hide_ms: int = 0) -> None:
        self._hide_timer.stop()
        self._state = state
        self._label = label
        if state in ("recording", "transcribing", "cleaning"):
            if not self._anim_timer.isActive():
                self._anim_timer.start()
        else:
            self._anim_timer.stop()

        self._reposition()
        self.show()
        self.update()

        if auto_hide_ms > 0:
            self._hide_timer.start(auto_hide_ms)

    def hide_overlay(self) -> None:
        self._hide_timer.stop()
        self._anim_timer.stop()
        self._state = "idle"
        self.hide()

    def _tick(self) -> None:
        self._pulse_phase = (self._pulse_phase + 0.18) % 6.28318
        self.update()

    def paintEvent(self, event: object) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        rect = self.rect().adjusted(2, 2, -2, -2)
        path = QPainterPath()
        path.addRoundedRect(rect, 22, 22)

        painter.fillPath(path, QColor(18, 20, 26, 232))
        border_color = {
            "recording": QColor(239, 68, 68, 200),
            "transcribing": QColor(59, 130, 246, 200),
            "cleaning": QColor(168, 85, 247, 200),
            "error": QColor(245, 158, 11, 220),
            "done": QColor(34, 197, 94, 200),
        }.get(self._state, QColor(148, 163, 184, 120))
        painter.setPen(QPen(border_color, 1.5))
        painter.drawPath(path)

        # Left indicator dot
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(border_color)
        painter.drawEllipse(16, 19, 10, 10)

        # Waveform bars while recording
        if self._state == "recording":
            bar_x = 36
            for lvl in self._levels:
                bar_h = max(4, int(lvl * 24))
                y = (self.height() - bar_h) // 2
                painter.setBrush(QColor(248, 113, 113, 235))
                painter.drawRoundedRect(bar_x, y, 4, bar_h, 2, 2)
                bar_x += 7

            painter.setPen(QColor(241, 245, 249))
            painter.drawText(142, 0, self.width() - 154, self.height(), Qt.AlignmentFlag.AlignVCenter, self._label)
        else:
            painter.setPen(QColor(241, 245, 249))
            painter.drawText(36, 0, self.width() - 48, self.height(), Qt.AlignmentFlag.AlignVCenter, self._label)
