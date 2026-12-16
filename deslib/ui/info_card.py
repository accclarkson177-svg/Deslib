"""Floating card with details of the book currently pulled off the shelf."""

from __future__ import annotations

import time

from PyQt6.QtCore import QPointF, QRect, QRectF, Qt, QTimer, QVariantAnimation
from PyQt6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen, QTextOption
from PyQt6.QtWidgets import QApplication, QWidget

from ..models import Book
from .theme import STATUS_COLORS, ui_font

CARD_WIDTH = 270
SHADOW = 14


def relative_day(timestamp: float) -> str:
    if not timestamp:
        return "还没打开过"
    days = int((time.time() - timestamp) // 86400)
    if days <= 0:
        return "今天读过"
    if days == 1:
        return "昨天读过"
    if days < 30:
        return f"{days} 天前读过"
    if days < 365:
        return f"{days // 30} 个月前读过"
    return "很久没读了"


class InfoCard(QWidget):
    def __init__(self) -> None:
        super().__init__(None, Qt.WindowType.ToolTip | Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._book: Book | None = None
        self._lines: list[tuple] = []
        self._pending: tuple[Book, QRect] | None = None
        self._delay = QTimer(self)
        self._delay.setSingleShot(True)
        self._delay.setInterval(220)
        self._delay.timeout.connect(self._show_pending)
        self._fade = QVariantAnimation(self)
        self._fade.setDuration(160)
        self._fade.valueChanged.connect(lambda v: self.setWindowOpacity(float(v)))

    # ------------------------------------------------------------------ api
    def present(self, book: Book, anchor: QRect) -> None:
        if self._book is not None and self._book.id == book.id and self.isVisible():
            self._place(anchor)
            return
        same_pending = self._pending is not None and self._pending[0].id == book.id
        self._pending = (book, anchor)
        if self.isVisible():
            self._show_pending()
        elif not (same_pending and self._delay.isActive()):
            self._delay.start()

    def dismiss(self) -> None:
        self._delay.stop()
        self._pending = None
        self._book = None
        self.hide()

    # ------------------------------------------------------------ internals
    def _show_pending(self) -> None:
        if self._pending is None:
            return
        book, anchor = self._pending
        self._pending = None
        was_visible = self.isVisible()
        self._book = book
        self._build(book)
        self._place(anchor)
        if not was_visible:
            self.setWindowOpacity(0.0)
            self.show()
            self._fade.stop()
            self._fade.setStartValue(0.0)
            self._fade.setEndValue(1.0)
            self._fade.start()
        self.update()

    def _build(self, book: Book) -> None:
        inner = CARD_WIDTH - 2 * SHADOW - 32
        title_font = ui_font(15, QFont.Weight.Bold)
        fm = QFontMetricsF(title_font)
        option = QTextOption()
        option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        title_rect = fm.boundingRect(QRectF(0, 0, inner, 200), int(Qt.TextFlag.TextWordWrap), book.title)
        title_h = min(title_rect.height(), fm.lineSpacing() * 3)

        meta_parts = []
        if book.author:
            meta_parts.append(book.author)
        if book.pages:
            meta_parts.append(f"{book.pages} 页")
        meta_parts.append(relative_day(book.last_opened))
        toc = [entry for entry in book.toc if entry and entry[0] <= 2][:5]

        self._lines = [("title", book.title, title_h), ("meta", " · ".join(meta_parts))]
        height = SHADOW * 2 + 16 + 22 + title_h + 6 + 18
        if toc:
            height += 14 + 4 + len(toc) * 20
            self._lines.append(("toc", toc))
        height += 14 + 16 + 14
        self.setFixedSize(CARD_WIDTH, round(height))

    def _place(self, anchor: QRect) -> None:
        screen = QApplication.screenAt(anchor.center()) or QApplication.primaryScreen()
        area = screen.availableGeometry()
        x = anchor.center().x() - self.width() // 2
        y = anchor.top() - self.height() + SHADOW - 4
        if y < area.top():
            y = anchor.bottom() + 30
        x = max(area.left(), min(x, area.right() - self.width()))
        self.move(x, y)

    def paintEvent(self, event) -> None:
        if self._book is None:
            return
        book = self._book
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        card = QRectF(SHADOW, SHADOW - 4, self.width() - 2 * SHADOW, self.height() - 2 * SHADOW)

        for i in range(SHADOW, 0, -1):
            alpha = int(36 * (1 - i / SHADOW) ** 2)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, alpha))
            p.drawRoundedRect(card.adjusted(-i, -i + 4, i, i + 4), 14 + i, 14 + i)

        path = QPainterPath()
        path.addRoundedRect(card, 14, 14)
        p.fillPath(path, QColor(30, 28, 26, 242))
        p.setPen(QPen(QColor(255, 255, 255, 26), 1))
        p.drawPath(path)

        # colour swatch strip on the left = the book's spine colour
        strip = QPainterPath()
        strip.addRoundedRect(QRectF(card.left() + 12, card.top() + 16, 4, 22), 2, 2)
        p.fillPath(strip, QColor(book.color))

        x = card.left() + 24
        inner = card.width() - 40
        y = card.top() + 14

        # status chip
        chip_font = ui_font(11, QFont.Weight.DemiBold)
        p.setFont(chip_font)
        label = book.status_label
        chip_w = p.fontMetrics().horizontalAdvance(label) + 18
        color = STATUS_COLORS.get(book.status, QColor(150, 150, 150))
        chip = QRectF(x, y + 1, chip_w, 20)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(color.red(), color.green(), color.blue(), 52))
        p.drawRoundedRect(chip, 10, 10)
        p.setPen(color.lighter(130))
        p.drawText(chip, Qt.AlignmentFlag.AlignCenter, label)
        y += 22 + 8

        for line in self._lines:
            kind = line[0]
            if kind == "title":
                p.setFont(ui_font(15, QFont.Weight.Bold))
                p.setPen(QColor(248, 243, 234))
                p.drawText(QRectF(x, y, inner, line[2] + 2), int(Qt.TextFlag.TextWordWrap), line[1])
                y += line[2] + 6
            elif kind == "meta":
                p.setFont(ui_font(12))
                p.setPen(QColor(248, 243, 234, 140))
                text = p.fontMetrics().elidedText(line[1], Qt.TextElideMode.ElideRight, int(inner))
                p.drawText(QRectF(x, y, inner, 18), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, text)
                y += 18
            elif kind == "toc":
                y += 8
                p.setPen(QPen(QColor(255, 255, 255, 22), 1))
                p.drawLine(QPointF(x, y), QPointF(x + inner, y))
                y += 10
                p.setFont(ui_font(12))
                for level, title, page in line[1]:
                    indent = 12 * (level - 1)
                    p.setPen(QColor(248, 243, 234, 200 if level == 1 else 140))
                    page_text = str(page)
                    page_w = p.fontMetrics().horizontalAdvance(page_text)
                    text = p.fontMetrics().elidedText(title, Qt.TextElideMode.ElideRight, int(inner - indent - page_w - 12))
                    p.drawText(QRectF(x + indent, y, inner, 20), Qt.AlignmentFlag.AlignVCenter, text)
                    p.setPen(QColor(248, 243, 234, 90))
                    p.drawText(QRectF(x, y, inner, 20), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, page_text)
                    y += 20

        y += 10
        p.setPen(QPen(QColor(255, 255, 255, 22), 1))
        p.drawLine(QPointF(x, y), QPointF(x + inner, y))
        y += 6
        p.setFont(ui_font(11))
        p.setPen(QColor(248, 243, 234, 110))
        p.drawText(QRectF(x, y, inner, 16), Qt.AlignmentFlag.AlignVCenter, "双击打开  ·  拖动排序  ·  右键更多")
        p.end()
