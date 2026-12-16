"""Programmatic app icon (tray, window, and the .ico used for the exe)."""

from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QIcon, QImage, QLinearGradient, QPainter, QPainterPath, QPixmap


def paint_icon(size: int) -> QImage:
    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    p = QPainter(image)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    s = size / 64.0
    p.scale(s, s)

    tile = QPainterPath()
    tile.addRoundedRect(QRectF(2, 2, 60, 60), 14, 14)
    bg = QLinearGradient(0, 2, 0, 62)
    bg.setColorAt(0, QColor(46, 52, 66))
    bg.setColorAt(1, QColor(24, 26, 34))
    p.fillPath(tile, bg)

    books = [  # x, width, height, colour
        (10, 8, 30, QColor(176, 58, 56)),
        (19, 6, 34, QColor(216, 170, 82)),
        (26, 9, 27, QColor(62, 112, 122)),
        (36, 7, 32, QColor(232, 222, 198)),
    ]
    shelf_y = 47
    for x, w, h, color in books:
        body = QPainterPath()
        body.addRoundedRect(QRectF(x, shelf_y - h, w, h), 1.3, 1.3)
        g = QLinearGradient(x, 0, x + w, 0)
        g.setColorAt(0, color.darker(150))
        g.setColorAt(0.35, color.lighter(112))
        g.setColorAt(1, color.darker(160))
        p.fillPath(body, g)
        p.fillRect(QRectF(x + 1, shelf_y - h + 4, w - 2, 1.0), QColor(255, 236, 190, 120))
        p.fillRect(QRectF(x + 1, shelf_y - 5, w - 2, 1.0), QColor(255, 236, 190, 120))

    # leaning book
    p.save()
    p.translate(44, shelf_y)
    p.rotate(11)
    lean = QPainterPath()
    lean.addRoundedRect(QRectF(0, -29, 6.5, 29), 1.3, 1.3)
    g = QLinearGradient(0, 0, 7, 0)
    g.setColorAt(0, QColor(60, 74, 120).darker(140))
    g.setColorAt(0.4, QColor(84, 100, 156))
    g.setColorAt(1, QColor(40, 50, 90))
    p.fillPath(lean, g)
    p.restore()

    board = QPainterPath()
    board.addRoundedRect(QRectF(7, shelf_y, 50, 6), 1.5, 1.5)
    bg2 = QLinearGradient(0, shelf_y, 0, shelf_y + 6)
    bg2.setColorAt(0, QColor(170, 116, 72))
    bg2.setColorAt(1, QColor(98, 62, 36))
    p.fillPath(board, bg2)
    p.end()
    return image


def app_icon() -> QIcon:
    icon = QIcon()
    for size in (16, 20, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(QPixmap.fromImage(paint_icon(size)))
    return icon
