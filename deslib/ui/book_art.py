"""Painting of book spines and covers (cached pixmaps)."""

from __future__ import annotations

import hashlib
import random
import time
from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)

from ..colors import relative_luminance
from ..models import Book, Status
from .theme import SPINE_LATIN, SPINE_SERIF, font

BASE_HEIGHT = 172
MAX_HEIGHT = 196


@dataclass(frozen=True)
class BookSize:
    thickness: float
    height: float
    cover_width: float


def _hash_byte(text: str, index: int = 0) -> int:
    return hashlib.sha1(text.encode("utf-8")).digest()[index]


def book_size(book: Book | None, seed: str, pages: int = 0, ratio: float = 1.414) -> BookSize:
    """Physical proportions: thickness from page count, height from page size."""

    if book is not None:
        pages, ratio = book.pages, book.page_ratio or 1.414
    thickness = min(60.0, max(22.0, 15.0 + pages * 0.058))
    jitter = (_hash_byte(seed, 1) % 9 - 4) * 3.0
    height = (BASE_HEIGHT + jitter) * min(1.06, max(0.80, ratio / 1.38))
    height = min(MAX_HEIGHT, height)
    cover_width = min(height * 1.05, max(height * 0.58, height / max(ratio, 0.3)))
    return BookSize(thickness, round(height), round(cover_width))


def dust_level(book: Book, now: float | None = None) -> int:
    """0-3: how long the book has waited untouched on the shelf."""

    if book.status == Status.DONE:
        return 0
    now = now or time.time()
    idle_days = (now - max(book.added_at, book.last_opened)) / 86400
    if idle_days < 21:
        return 0
    if idle_days < 45:
        return 1
    if idle_days < 90:
        return 2
    return 3


# ---------------------------------------------------------------------------
_NOISE: QImage | None = None


def _noise() -> QImage:
    """Tileable speckle texture that gives spines a cloth feel."""

    global _NOISE
    if _NOISE is None:
        size = 96
        image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(Qt.GlobalColor.transparent)
        rng = random.Random(42)
        painter = QPainter(image)
        for _ in range(size * size // 3):
            x, y = rng.randrange(size), rng.randrange(size)
            light = rng.random() < 0.5
            alpha = rng.randrange(6, 22)
            painter.setPen(QColor(255, 255, 255, alpha) if light else QColor(0, 0, 0, alpha + 6))
            painter.drawPoint(x, y)
        # faint vertical weave
        for x in range(0, size, 2):
            painter.setPen(QColor(0, 0, 0, 7))
            painter.drawLine(x, 0, x, size)
        painter.end()
        _NOISE = image
    return _NOISE


def _is_cjk(ch: str) -> bool:
    code = ord(ch)
    return (
        0x2E80 <= code <= 0x9FFF
        or 0xF900 <= code <= 0xFAFF
        or 0xFF00 <= code <= 0xFFEF
        or 0x3000 <= code <= 0x303F
        or 0x20000 <= code <= 0x2FA1F
    )


def _segments(text: str) -> list[tuple[str, str]]:
    segments: list[tuple[str, str]] = []
    buffer = ""
    for ch in text:
        if _is_cjk(ch):
            if buffer.strip():
                segments.append(("latin", buffer.strip()))
            buffer = ""
            segments.append(("cjk", ch))
        else:
            buffer += ch
    if buffer.strip():
        segments.append(("latin", buffer.strip()))
    return segments


class SpineArt:
    """Renders and caches spine / cover pixmaps."""

    def __init__(self) -> None:
        self._spines: dict[tuple, QPixmap] = {}
        self._covers: dict[tuple, QPixmap] = {}
        self._cover_images: dict[str, QImage] = {}

    def clear(self) -> None:
        self._spines.clear()
        self._covers.clear()
        self._cover_images.clear()

    def forget(self, book_id: str) -> None:
        self._spines = {k: v for k, v in self._spines.items() if k[0] != book_id}
        self._covers = {k: v for k, v in self._covers.items() if k[0] != book_id}

    # ------------------------------------------------------------- colours
    @staticmethod
    def cloth(book: Book) -> QColor:
        color = QColor(book.color)
        if book.status == Status.DONE:
            h, s, l, a = color.getHslF()
            color = QColor.fromHslF(h, s * 0.62, min(0.62, l * 1.12 + 0.04), a)
        return color

    @staticmethod
    def ink(cloth: QColor) -> tuple[QColor, QColor, bool]:
        """(title colour, ornament colour, cloth_is_dark)."""

        dark = relative_luminance(cloth.name()) < 0.2
        if dark:
            return QColor(241, 228, 196), QColor(214, 180, 104), True
        return QColor(40, 32, 26), cloth.darker(175), False

    # -------------------------------------------------------------- spine
    def spine(self, book: Book, size: BookSize, dpr: float) -> QPixmap:
        key = (book.id, book.color, book.title, book.status, dust_level(book), size.thickness, size.height, dpr)
        cached = self._spines.get(key)
        if cached is None:
            cached = self._paint_spine(book, size, dpr)
            self._spines[key] = cached
        return cached

    def _paint_spine(self, book: Book, size: BookSize, dpr: float) -> QPixmap:
        w, h = size.thickness, size.height
        pixmap = QPixmap(round(w * dpr), round(h * dpr))
        pixmap.setDevicePixelRatio(dpr)
        pixmap.fill(Qt.GlobalColor.transparent)
        p = QPainter(pixmap)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing
                         | QPainter.RenderHint.SmoothPixmapTransform)

        cloth = self.cloth(book)
        title_color, ornament, dark = self.ink(cloth)
        body = QRectF(0, 0, w, h)
        path = QPainterPath()
        path.addRoundedRect(body, 2.2, 2.2)

        # rounded spine: dark edges, soft highlight a third of the way in
        grad = QLinearGradient(0, 0, w, 0)
        grad.setColorAt(0.00, cloth.darker(175))
        grad.setColorAt(0.07, cloth.darker(118))
        grad.setColorAt(0.30, cloth.lighter(116))
        grad.setColorAt(0.55, cloth)
        grad.setColorAt(0.90, cloth.darker(122))
        grad.setColorAt(1.00, cloth.darker(190))
        p.fillPath(path, grad)

        p.save()
        p.setClipPath(path)
        p.drawTiledPixmap(body, QPixmap.fromImage(_noise()))
        # head & tail caps catch a little light
        cap = QLinearGradient(0, 0, 0, 7)
        cap.setColorAt(0, QColor(255, 255, 255, 46))
        cap.setColorAt(1, QColor(255, 255, 255, 0))
        p.fillRect(QRectF(0, 0, w, 7), cap)
        tail = QLinearGradient(0, h - 8, 0, h)
        tail.setColorAt(0, QColor(0, 0, 0, 0))
        tail.setColorAt(1, QColor(0, 0, 0, 70))
        p.fillRect(QRectF(0, h - 8, w, 8), tail)
        p.restore()

        # foil bands
        band_pen = QPen(ornament, 1.0)
        p.setPen(band_pen)
        inset = 3.5
        for y in (11.5, 14.5, h - 15.5, h - 12.5):
            p.drawLine(QPointF(inset, y), QPointF(w - inset, y))

        # bottom ornament or "finished" tick
        mark_y = h - 25
        if book.status == Status.DONE:
            p.setPen(QPen(ornament.lighter(115), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            cx = w / 2
            tick = QPainterPath(QPointF(cx - 4, mark_y))
            tick.lineTo(cx - 1, mark_y + 3)
            tick.lineTo(cx + 4.5, mark_y - 3.5)
            p.drawPath(tick)
        else:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(ornament)
            cx, r = w / 2, 2.6
            diamond = QPainterPath(QPointF(cx, mark_y - r))
            diamond.lineTo(cx + r, mark_y)
            diamond.lineTo(cx, mark_y + r)
            diamond.lineTo(cx - r, mark_y)
            diamond.closeSubpath()
            p.drawPath(diamond)

        self._paint_title(p, book.title, w, 21.0, h - 33.0, title_color, dark)

        # dust settles on books that wait too long
        level = dust_level(book)
        if level:
            dust = QLinearGradient(0, 0, 0, 30)
            dust.setColorAt(0, QColor(214, 208, 196, 40 + 45 * level))
            dust.setColorAt(1, QColor(214, 208, 196, 0))
            p.save()
            p.setClipPath(path)
            p.fillRect(QRectF(0, 0, w, 30), dust)
            rng = random.Random(book.id)
            p.setPen(Qt.PenStyle.NoPen)
            for _ in range(10 * level):
                p.setBrush(QColor(236, 230, 220, rng.randrange(50, 120)))
                p.drawEllipse(QPointF(rng.uniform(2, w - 2), rng.uniform(0, 12 + 6 * level)), 0.6, 0.6)
            p.restore()

        p.setPen(QPen(QColor(0, 0, 0, 110), 0.8))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        p.end()
        return pixmap

    def _paint_title(self, p: QPainter, title: str, w: float, top: float, bottom: float,
                     color: QColor, dark: bool) -> None:
        available = bottom - top
        segments = _segments(title)
        if not segments:
            return
        has_cjk = any(kind == "cjk" for kind, _ in segments)
        start_px = min(17.0, max(11.0, w * 0.42)) if has_cjk else min(15.0, max(10.0, w * 0.38))
        weight = QFont.Weight.DemiBold

        def metrics(px: float):
            cjk_font = font(SPINE_SERIF, px, weight)
            latin_font = font(SPINE_LATIN, px * 0.92, weight)
            return cjk_font, latin_font, QFontMetricsF(cjk_font), QFontMetricsF(latin_font)

        def lengths(segs, fm_c, fm_l):
            step = fm_c.height() * 0.94
            out = []
            for kind, text in segs:
                out.append(step if kind == "cjk" else fm_l.horizontalAdvance(text) + step * 0.3)
            return out

        px = start_px
        while True:
            cjk_font, latin_font, fm_c, fm_l = metrics(px)
            segs = list(segments)
            lens = lengths(segs, fm_c, fm_l)
            if sum(lens) <= available or px <= 9.5:
                break
            px -= 0.5

        ellipsis = ("cjk", "︙") if has_cjk else ("latin", "…")
        if sum(lens) > available:
            while segs and sum(lengths(segs + [ellipsis], fm_c, fm_l)) > available:
                kind, text = segs[-1]
                if kind == "latin" and len(text) > 1:
                    segs[-1] = (kind, text[:-1].rstrip())
                else:
                    segs.pop()
            segs.append(ellipsis)
            lens = lengths(segs, fm_c, fm_l)

        total = sum(lens)
        y = top + max(0.0, (available - total) * 0.18)   # optical: sit a bit high
        cx = w / 2
        shadow = QColor(0, 0, 0, 120) if dark else QColor(255, 255, 255, 80)

        for (kind, text), length in zip(segs, lens):
            if kind == "cjk":
                p.setFont(cjk_font)
                rect = QRectF(0, y, w, length)
                p.setPen(shadow)
                p.drawText(rect.translated(0, 0.8), Qt.AlignmentFlag.AlignCenter, text)
                p.setPen(color)
                p.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)
            else:
                p.save()
                p.setFont(latin_font)
                p.translate(cx, y + length / 2)
                p.rotate(90)
                rect = QRectF(-length / 2, -fm_l.height() / 2, length, fm_l.height())
                p.setPen(shadow)
                p.drawText(rect.translated(0, 0.8), Qt.AlignmentFlag.AlignCenter, text)
                p.setPen(color)
                p.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)
                p.restore()
            y += length

    # -------------------------------------------------------------- cover
    def cover(self, book: Book, cover_path: Path, size: BookSize, dpr: float) -> QPixmap:
        key = (book.id, str(cover_path), size.cover_width, size.height, dpr)
        cached = self._covers.get(key)
        if cached is not None:
            return cached

        w, h = size.cover_width, size.height
        pixmap = QPixmap(round(w * dpr), round(h * dpr))
        pixmap.setDevicePixelRatio(dpr)
        pixmap.fill(Qt.GlobalColor.transparent)
        p = QPainter(pixmap)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        rect = QRectF(0, 0, w, h)
        path = QPainterPath()
        path.addRoundedRect(rect, 2.5, 2.5)
        p.setClipPath(path)

        image = self._cover_images.get(str(cover_path))
        if image is None:
            image = QImage(str(cover_path))
            self._cover_images[str(cover_path)] = image
        if image.isNull():
            p.fillRect(rect, self.cloth(book))
        else:
            scaled = image.scaled(round(w * dpr), round(h * dpr), Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                  Qt.TransformationMode.SmoothTransformation)
            sx = (scaled.width() - w * dpr) / 2
            sy = (scaled.height() - h * dpr) / 2
            p.drawImage(rect, scaled, QRectF(sx, sy, w * dpr, h * dpr))

        # hinge groove near the spine and a faint board edge
        hinge = QLinearGradient(0, 0, 12, 0)
        hinge.setColorAt(0.0, QColor(0, 0, 0, 120))
        hinge.setColorAt(0.35, QColor(255, 255, 255, 30))
        hinge.setColorAt(0.55, QColor(0, 0, 0, 40))
        hinge.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.fillRect(QRectF(0, 0, 12, h), hinge)
        sheen = QLinearGradient(0, 0, w, h)
        sheen.setColorAt(0.0, QColor(255, 255, 255, 26))
        sheen.setColorAt(0.5, QColor(255, 255, 255, 0))
        sheen.setColorAt(1.0, QColor(0, 0, 0, 30))
        p.fillRect(rect, sheen)
        p.setClipping(False)
        p.setPen(QPen(QColor(0, 0, 0, 90), 0.8))
        p.drawPath(path)
        p.end()
        self._covers[key] = pixmap
        return pixmap

    # -------------------------------------------------------------- ghost
    def ghost(self, title: str, size: BookSize, dpr: float, phase: float) -> QPixmap:
        """Translucent placeholder shown while a PDF is being imported."""

        w, h = size.thickness, size.height
        pixmap = QPixmap(round(w * dpr), round(h * dpr))
        pixmap.setDevicePixelRatio(dpr)
        pixmap.fill(Qt.GlobalColor.transparent)
        p = QPainter(pixmap)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(QRectF(0.5, 0.5, w - 1, h - 1), 2.5, 2.5)
        p.fillPath(path, QColor(255, 255, 255, 38))
        shimmer_y = (phase % 1.0) * (h + 60) - 30
        grad = QLinearGradient(0, shimmer_y - 30, 0, shimmer_y + 30)
        grad.setColorAt(0, QColor(255, 255, 255, 0))
        grad.setColorAt(0.5, QColor(255, 255, 255, 90))
        grad.setColorAt(1, QColor(255, 255, 255, 0))
        p.fillPath(path, grad)
        pen = QPen(QColor(255, 255, 255, 150), 1, Qt.PenStyle.DashLine)
        pen.setDashPattern([3, 3])
        p.setPen(pen)
        p.drawPath(path)
        self._paint_title(p, title, w, 18.0, h - 18.0, QColor(255, 255, 255, 210), True)
        p.end()
        return pixmap
