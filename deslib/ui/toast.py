"""Small transient notification bubble with an optional action (e.g. 撤销)."""

from __future__ import annotations

from typing import Callable

from PyQt6.QtCore import QPoint, QRect, QRectF, Qt, QTimer, QVariantAnimation
from PyQt6.QtGui import QColor, QFont, QMouseEvent, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QApplication, QWidget

from .theme import ui_font

PAD_X = 16
HEIGHT = 40
SHADOW = 10


class Toast(QWidget):
    def __init__(self) -> None:
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self._text = ""
        self._kind = "info"
        self._action_text = ""
        self._action: Callable[[], None] | None = None
        self._on_expire: Callable[[], None] | None = None
        self._action_rect = QRectF()
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self._expire)
        self._fade = QVariantAnimation(self)
        self._fade.setDuration(180)
        self._fade.valueChanged.connect(lambda v: self.setWindowOpacity(float(v)))
        self._fade.finished.connect(self._fade_done)

    def show_message(self, text: str, anchor: QRect, kind: str = "info", action_text: str = "",
                     action: Callable[[], None] | None = None, on_expire: Callable[[], None] | None = None,
                     duration: int = 3200) -> None:
        if self._on_expire is not None:          # previous toast replaced: finalize it
            callback, self._on_expire = self._on_expire, None
            callback()
        self._text, self._kind = text, kind
        self._action_text, self._action, self._on_expire = action_text, action, on_expire

        f = ui_font(13, QFont.Weight.Medium)
        self.setFont(f)
        fm = self.fontMetrics()
        width = PAD_X + 18 + fm.horizontalAdvance(text) + PAD_X
        if action_text:
            width += 14 + ui_font_width(action_text) + 20
        self.setFixedSize(width + 2 * SHADOW, HEIGHT + 2 * SHADOW)

        screen = QApplication.screenAt(anchor.center()) or QApplication.primaryScreen()
        area = screen.availableGeometry()
        x = anchor.center().x() - self.width() // 2
        y = anchor.bottom() - 4
        if y + self.height() > area.bottom():
            y = anchor.top() - self.height() + 4
        self.move(QPoint(max(area.left(), min(x, area.right() - self.width())), y))

        self._fade.stop()
        self.setWindowOpacity(0.0)
        self.show()
        self.raise_()
        self._fade.setStartValue(self.windowOpacity())
        self._fade.setEndValue(1.0)
        self._fade.start()
        self._hide_timer.start(duration)
        self.update()

    def _expire(self) -> None:
        if self._on_expire is not None:
            callback, self._on_expire = self._on_expire, None
            callback()
        self._fade.stop()
        self._fade.setStartValue(self.windowOpacity())
        self._fade.setEndValue(0.0)
        self._fade.start()

    def _fade_done(self) -> None:
        if self.windowOpacity() < 0.05:
            self.hide()

    def flush(self) -> None:
        self._hide_timer.stop()
        if self._on_expire is not None:
            callback, self._on_expire = self._on_expire, None
            callback()
        self.hide()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self._action and self._action_rect.contains(event.position()):
            action, self._action = self._action, None
            self._on_expire = None
            action()
            self._hide_timer.stop()
            self._expire()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        box = QRectF(SHADOW, SHADOW, self.width() - 2 * SHADOW, HEIGHT)
        for i in range(SHADOW, 0, -1):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, int(30 * (1 - i / SHADOW) ** 2)))
            p.drawRoundedRect(box.adjusted(-i, -i + 3, i, i + 3), HEIGHT / 2 + i, HEIGHT / 2 + i)
        path = QPainterPath()
        path.addRoundedRect(box, HEIGHT / 2, HEIGHT / 2)
        p.fillPath(path, QColor(30, 28, 26, 240))
        p.setPen(QPen(QColor(255, 255, 255, 26), 1))
        p.drawPath(path)

        dot = {"info": QColor(120, 190, 140), "error": QColor(226, 96, 86), "warn": QColor(230, 180, 90)}[self._kind]
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(dot)
        p.drawEllipse(QRectF(box.left() + PAD_X + 3, box.center().y() - 3.5, 7, 7))

        p.setFont(ui_font(13, QFont.Weight.Medium))
        p.setPen(QColor(246, 240, 230))
        text_x = box.left() + PAD_X + 18
        text_w = p.fontMetrics().horizontalAdvance(self._text)
        p.drawText(QRectF(text_x, box.top(), text_w + 2, HEIGHT), Qt.AlignmentFlag.AlignVCenter, self._text)

        if self._action_text:
            p.setFont(ui_font(13, QFont.Weight.Bold))
            aw = p.fontMetrics().horizontalAdvance(self._action_text) + 20
            self._action_rect = QRectF(box.right() - PAD_X - aw + 8, box.top() + 7, aw, HEIGHT - 14)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 255, 255, 30))
            p.drawRoundedRect(self._action_rect, 9, 9)
            p.setPen(QColor(255, 214, 150))
            p.drawText(self._action_rect, Qt.AlignmentFlag.AlignCenter, self._action_text)
        p.end()


def ui_font_width(text: str) -> int:
    from PyQt6.QtGui import QFontMetrics

    return QFontMetrics(ui_font(13, QFont.Weight.Bold)).horizontalAdvance(text)
