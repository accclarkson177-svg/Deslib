"""The bookshelf: a single custom-painted widget.

Each book is drawn as a small 3-D box with two visible faces - the spine and
the front cover. Hovering a book "pulls it out": it lifts and turns about its
front hinge until the cover faces you, while its neighbours slide apart. The
geometry is a hand-rolled perspective projection mapped onto the cached spine
/ cover pixmaps with ``QTransform.quadToQuad``.
"""

from __future__ import annotations

import math
import random
from pathlib import Path

from PyQt6.QtCore import QElapsedTimer, QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import (
    QColor,
    QContextMenuEvent,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDragMoveEvent,
    QDropEvent,
    QFont,
    QFontMetrics,
    QImage,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
    QRadialGradient,
    QTransform,
)
from PyQt6.QtWidgets import QApplication, QWidget

from ..models import Book, Status
from .book_art import MAX_HEIGHT, BookSize, SpineArt, book_size
from .theme import MATERIALS, RIBBON, ShelfMaterial, ui_font

THETA_MAX = math.radians(80)
PERSPECTIVE = 900.0
MARGIN = 12            # transparent outer margin
PAD = 22               # inner padding at both ends of a board
GAP = 2                # space between books at rest
TOP_SPACE = 34         # room above the tallest book (lift + ribbon)
BOARD_TOP = 8          # visible depth of the board's top face
BOARD_FRONT = 13       # height of the board's front edge
BELOW = 42             # shadow / reflection under the board
ROW_HEIGHT = TOP_SPACE + MAX_HEIGHT + BOARD_TOP + BOARD_FRONT + BELOW
LIFT = 12.0


def _ease(current: float, target: float, rate: float, dt: float) -> float:
    return current + (target - current) * (1.0 - math.exp(-rate * dt))


def _quad_transform(width: float, height: float, quad: list[QPointF]) -> QTransform | None:
    source = QPolygonF([QPointF(0, 0), QPointF(width, 0), QPointF(width, height), QPointF(0, height)])
    target = QPolygonF(quad)
    transform = QTransform()
    ok = QTransform.quadToQuad(source, target, transform)
    return transform if ok else None


class ShelfItem:
    def __init__(self, key: str, book: Book | None = None, ghost_title: str = "") -> None:
        self.key = key
        self.book = book
        self.ghost_title = ghost_title
        self.size: BookSize = book_size(book, key, pages=280)
        self.pull = 0.0
        self.pull_target = 0.0
        self.x: float | None = None
        self.base: float | None = None
        self.tx = 0.0
        self.tbase = 0.0
        self.row = 0
        self.appear = 1.0

    @property
    def ghost(self) -> bool:
        return self.book is None

    def refresh_size(self) -> None:
        self.size = book_size(self.book, self.key, pages=280)

    def width_at(self, pull: float) -> float:
        theta = pull * THETA_MAX
        return self.size.thickness * math.cos(theta) + self.size.cover_width * math.sin(theta)

    @property
    def max_width(self) -> float:
        return self.width_at(1.0)


class ShelfView(QWidget):
    openRequested = pyqtSignal(str)
    contextRequested = pyqtSignal(str, QPoint)          # book id ("" = shelf), global pos
    filesDropped = pyqtSignal(list)
    orderChanged = pyqtSignal(list)
    shelfWidthChanged = pyqtSignal(int)
    windowMoved = pyqtSignal()
    hoverChanged = pyqtSignal(str, QRect)               # book id ("" = none), global rect
    sizeChanged = pyqtSignal(QSize)
    updateBadgeClicked = pyqtSignal()

    def __init__(self, cover_resolver, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setAcceptDrops(True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._cover_resolver = cover_resolver      # Book -> Path
        self.art = SpineArt()
        self.items: list[ShelfItem] = []
        self.material: ShelfMaterial = MATERIALS["walnut"]
        self.fixed_width = 0                       # user chosen inner width (0 = auto)
        self.locked = False
        self.update_version = ""                   # non-empty when a newer GitHub release exists
        self._inner_width = 380.0
        self._right_air = 120.0
        self._rows = 1
        self._board_cache: dict[tuple, QPixmap] = {}

        self._hover_key: str | None = None
        self._press_key: str | None = None
        self._press_pos = QPointF()
        self._drag_item: ShelfItem | None = None
        self._drag_dx = 0.0
        self._drag_pos = QPointF()
        self._window_drag: QPoint | None = None
        self._resizing = False
        self._drop_active = False
        self._ghost_phase = 0.0

        self._clock = QElapsedTimer()
        self._clock.start()
        self._last_tick = 0
        self._timer = QTimer(self)
        self._timer.setInterval(15)
        self._timer.timeout.connect(self._tick)
        self.relayout()

    # ================================================================ data
    def set_material(self, key: str) -> None:
        self.material = MATERIALS.get(key, MATERIALS["walnut"])
        self._board_cache.clear()
        self.update()

    def sync(self, books: list[Book], animate_new: bool = True) -> None:
        """Mirror the library order, keeping animation state of known books."""

        existing = {item.key: item for item in self.items if not item.ghost}
        ghosts = [item for item in self.items if item.ghost]
        new_items: list[ShelfItem] = []
        for book in books:
            item = existing.get(book.id)
            if item is None:
                item = ShelfItem(book.id, book)
                if animate_new:
                    item.appear = 0.0
                    # take over the slot of a finished ghost, if any
                    if ghosts and ghosts[0].x is not None:
                        item.x, item.base = ghosts[0].x, ghosts[0].base
            else:
                item.book = book
                item.refresh_size()
            new_items.append(item)
        self.items = new_items + ghosts
        if self._hover_key and self._hover_key not in {i.key for i in self.items}:
            self._set_hover(None)
        self.relayout()

    def book_updated(self, book: Book) -> None:
        for item in self.items:
            if item.key == book.id:
                item.book = book
                item.refresh_size()
        self.relayout()

    def add_ghost(self, token: str, title: str) -> None:
        item = ShelfItem("ghost:" + token, None, title)
        item.appear = 0.0
        self.items.append(item)
        self.relayout()

    def remove_ghost(self, token: str) -> None:
        self.items = [i for i in self.items if i.key != "ghost:" + token]
        self.relayout()

    # ============================================================== layout
    BOOKEND_ROOM = 16.0

    def _reserve(self) -> float:
        """Extra horizontal room needed when the widest book swings its cover out."""

        real = [i for i in self.items if not i.ghost]
        if not real:
            return 0.0
        return max(i.max_width - i.size.thickness for i in real) + 18.0

    def set_update_version(self, version: str) -> None:
        if version != self.update_version:
            self.update_version = version
            self.update()

    def relayout(self) -> None:
        reserve = self._reserve()
        screen = self.screen() or QApplication.primaryScreen()
        screen_w = screen.availableGeometry().width() if screen else 1600
        rest_widths = [i.size.thickness for i in self.items]
        content = sum(rest_widths) + GAP * max(0, len(rest_widths) - 1)
        widest_spine = max(rest_widths, default=40.0)

        if not self.items:
            inner = 380.0
        elif self.fixed_width:
            min_inner = max(96.0, widest_spine + self.BOOKEND_ROOM)
            max_inner = max(min_inner, screen_w - 2 * (MARGIN + PAD) - reserve)
            inner = max(min_inner, min(float(self.fixed_width), max_inner))
        else:
            max_auto = max(300.0, min(screen_w * 0.72, screen_w - 2 * (MARGIN + PAD) - reserve))
            inner = min(max(content + self.BOOKEND_ROOM + 24.0, 220.0), max_auto)

        # Books wrap ONLY when resting spines + bookend actually fill the wooden plank.
        capacity = max(widest_spine, inner - self.BOOKEND_ROOM) + 0.5

        row, used = 0, 0.0
        for item in self.items:
            if used > 0 and used + GAP + item.size.thickness > capacity:
                row += 1
                used = 0.0
            used += (GAP if used > 0 else 0) + item.size.thickness
            item.row = row
        rows = row + 1
        right_air = max(float(MARGIN), round(reserve))

        changed = (
            (rows != self._rows)
            or abs(inner - self._inner_width) > 0.5
            or abs(right_air - self._right_air) > 0.5
        )
        self._inner_width, self._rows, self._right_air = inner, rows, right_air
        if changed:
            self._board_cache.clear()
            self.updateGeometry()
            self.sizeChanged.emit(self.sizeHint())
        self._kick()

    def sizeHint(self) -> QSize:
        width = round(MARGIN + self._board_width() + self._right_air)
        height = round(self._rows * ROW_HEIGHT + MARGIN)
        return QSize(width, height)

    def _row_top(self, row: int) -> float:
        return MARGIN + row * ROW_HEIGHT

    def _base(self, row: int) -> float:
        return self._row_top(row) + TOP_SPACE + MAX_HEIGHT

    def _board_left(self) -> float:
        return MARGIN

    def _board_width(self) -> float:
        return self._inner_width + 2 * PAD

    # ============================================================ animation
    def _kick(self) -> None:
        if not self._timer.isActive():
            self._last_tick = self._clock.elapsed()
            self._timer.start()
        self.update()

    def _tick(self) -> None:
        now = self._clock.elapsed()
        dt = min(0.05, max(0.001, (now - self._last_tick) / 1000.0))
        self._last_tick = now
        settled = True

        for item in self.items:
            target = 1.0 if (item.key == self._hover_key and self._drag_item is None and not item.ghost) else 0.0
            item.pull_target = target
            new_pull = _ease(item.pull, target, 11.0, dt)
            if abs(new_pull - target) < 0.002:
                new_pull = target
            else:
                settled = False
            item.pull = new_pull
            if item.appear < 1.0:
                item.appear = min(1.0, item.appear + dt * 2.6)
                settled = False

        # target positions follow the *current* pull so spreading matches the turn;
        # when a full plank overflows during hover, nudge slightly into the left pad
        # so neighbouring spines stay standing on the wood while the cover swings right.
        cursor: dict[int, float] = {}
        for row in range(self._rows):
            row_items = [i for i in self.items if i.row == row]
            if not row_items:
                continue
            widths = [
                i.size.thickness if i is self._drag_item else i.width_at(i.pull)
                for i in row_items
            ]
            total_w = sum(widths) + GAP * max(0, len(widths) - 1)
            overflow = max(0.0, total_w - (self._inner_width - 4.0))
            nudge = min(PAD - 6.0, overflow * 0.55)
            left = self._board_left() + PAD - nudge
            base = self._base(row)
            for item, width in zip(row_items, widths):
                item.tx = left
                item.tbase = base
                left += width + GAP
            cursor[row] = left
        self._row_ends = cursor

        for item in self.items:
            if item.x is None or item.base is None:
                item.x, item.base = item.tx, item.tbase
                continue
            nx = _ease(item.x, item.tx, 24.0, dt)
            nb = _ease(item.base, item.tbase, 18.0, dt)
            if abs(nx - item.tx) < 0.05 and abs(nb - item.tbase) < 0.05:
                nx, nb = item.tx, item.tbase
            else:
                settled = False
            item.x, item.base = nx, nb

        if any(i.ghost for i in self.items):
            self._ghost_phase += dt * 0.7
            settled = False
        if self._drag_item is not None:
            settled = False

        if self._hover_key:
            self._emit_hover_geometry()
        self.update()
        if settled:
            self._timer.stop()

    # ============================================================ geometry
    def _faces(self, item: ShelfItem, x: float, base: float, lift: float):
        """Return (spine quad, cover quad, theta) in widget coordinates."""

        s = item.size
        theta = item.pull * THETA_MAX
        sw = s.thickness * math.cos(theta)
        cw = s.cover_width * math.sin(theta)
        hinge = x + sw
        horizon = base - lift - 0.26 * s.height

        def edge(depth: float) -> tuple[float, float]:
            scale = PERSPECTIVE / (PERSPECTIVE + depth)
            return horizon - 0.74 * s.height * scale, horizon + 0.26 * s.height * scale

        lt, lb = edge(s.thickness * math.sin(theta))
        ht, hb = edge(0.0)
        rt, rb = edge(s.cover_width * math.cos(theta))
        spine = [QPointF(x, lt), QPointF(hinge, ht), QPointF(hinge, hb), QPointF(x, lb)] if sw > 0.35 else None
        cover = [QPointF(hinge, ht), QPointF(hinge + cw, rt), QPointF(hinge + cw, rb), QPointF(hinge, hb)] if cw > 0.35 else None
        return spine, cover, theta

    def _item_rect(self, item: ShelfItem) -> QRectF:
        x = item.x if item.x is not None else item.tx
        base = item.base if item.base is not None else item.tbase
        lift = LIFT * item.pull
        return QRectF(x, base - lift - item.size.height - 2, item.width_at(item.pull), item.size.height + 2)

    def item_at(self, pos: QPointF) -> ShelfItem | None:
        for item in self.items:
            if item is self._drag_item:
                continue
            row_top = self._row_top(item.row) + TOP_SPACE - 18
            base = self._base(item.row)
            if not (row_top <= pos.y() <= base + BOARD_TOP):
                continue
            x = item.x if item.x is not None else item.tx
            if x <= pos.x() < x + item.width_at(item.pull) + GAP:
                return item
        return None

    def _grip_rect(self, row: int = 0) -> QRectF:
        right = self._board_left() + self._board_width()
        base = self._base(row)
        return QRectF(right - 16, base - 4, 22, BOARD_TOP + BOARD_FRONT + 8)

    def _in_any_grip(self, pos: QPointF) -> bool:
        return any(self._grip_rect(r).contains(pos) for r in range(self._rows))

    def _update_badge_rect(self) -> QRectF:
        if not self.update_version:
            return QRectF()
        label = f"✦ 新版 v{self.update_version}"
        fm = QFontMetrics(ui_font(11, QFont.Weight.Bold))
        w = max(84.0, fm.horizontalAdvance(label) + 20.0)
        right = self._board_left() + self._board_width()
        base = self._base(0)
        return QRectF(right - w - 4, base + BOARD_TOP + BOARD_FRONT + 4, w, 22.0)

    # ================================================================ paint
    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform
                         | QPainter.RenderHint.TextAntialiasing)
        # Near-invisible fill ONLY over the plank column so transparent air to the right stays click-through.
        p.fillRect(QRectF(self._board_left(), 0, self._board_width(), self.height()), QColor(0, 0, 0, 1))
        dpr = self.devicePixelRatioF()

        for row in range(self._rows):
            self._paint_board(p, row, dpr)

        for row in range(self._rows):
            row_items = [i for i in self.items if i.row == row and i is not self._drag_item]
            if self.material.reflective:
                self._paint_reflections(p, row, row_items, dpr)
            for item in row_items:
                self._paint_contact_shadow(p, item)
            for item in row_items:
                self._paint_item(p, item, dpr)
            self._paint_bookend(p, row)

        if self._drag_item is not None:
            self._paint_drag_item(p, dpr)
        if not self.items:
            self._paint_empty_state(p)
        if self._drop_active:
            self._paint_drop_overlay(p)
        if self.underMouse() and not self.locked and self.items:
            self._paint_grip(p)
        if self.update_version:
            self._paint_update_badge(p)
        p.end()

    # -- board ----------------------------------------------------------------
    def _paint_board(self, p: QPainter, row: int, dpr: float) -> None:
        width = self._board_width()
        key = (self.material.key, round(width), row, dpr)
        pix = self._board_cache.get(key)
        if pix is None:
            pix = self._render_board(width, row, dpr)
            self._board_cache[key] = pix
        p.drawPixmap(QPointF(self._board_left() - 10, self._base(row) - 4), pix)

    def _render_board(self, width: float, row: int, dpr: float) -> QPixmap:
        m = self.material
        total_h = BOARD_TOP + BOARD_FRONT + BELOW
        pix = QPixmap(round((width + 20) * dpr), round(total_h * dpr))
        pix.setDevicePixelRatio(dpr)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.translate(10, 0)
        front_y = BOARD_TOP
        bottom_y = BOARD_TOP + BOARD_FRONT

        # cast shadow on the "wall" below
        for i in range(10):
            alpha = int(m.shadow * (1 - i / 10) ** 2 * 0.35)
            spread = i * 1.6
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0, 0, 0, alpha))
            p.drawRoundedRect(QRectF(6 - spread * 0.4, bottom_y - 2 + i * 1.4, width - 12 + spread * 0.8, 6 + spread),
                              4 + spread, 4 + spread)

        if m.brackets:
            for fx in (0.13, 0.87):
                bx = width * fx
                path = QPainterPath(QPointF(bx - 3, bottom_y))
                path.lineTo(bx + 3, bottom_y)
                path.lineTo(bx + 2, bottom_y + 20)
                path.lineTo(bx - 2, bottom_y + 20)
                path.closeSubpath()
                grad = QLinearGradient(bx - 3, 0, bx + 3, 0)
                grad.setColorAt(0, QColor(30, 27, 25))
                grad.setColorAt(0.4, QColor(78, 72, 66))
                grad.setColorAt(1, QColor(24, 22, 20))
                p.fillPath(path, grad)

        # top face, drawn as a shallow trapezoid for depth
        top = QPainterPath(QPointF(3, 0))
        top.lineTo(width - 3, 0)
        top.lineTo(width, front_y)
        top.lineTo(0, front_y)
        top.closeSubpath()
        tg = QLinearGradient(0, 0, 0, front_y)
        tg.setColorAt(0, m.top_far)
        tg.setColorAt(1, m.top_near)
        p.fillPath(top, tg)

        # front edge
        front = QPainterPath()
        front.addRoundedRect(QRectF(0, front_y, width, BOARD_FRONT), 1.5, 1.5)
        fg = QLinearGradient(0, front_y, 0, bottom_y)
        fg.setColorAt(0, m.front_top)
        fg.setColorAt(1, m.front_bottom)
        p.fillPath(front, fg)

        if m.grain.alpha():
            rng = random.Random(row * 31 + 7)
            p.save()
            p.setClipPath(front)
            for _ in range(7):
                y0 = front_y + rng.uniform(1.5, BOARD_FRONT - 1.5)
                amp = rng.uniform(0.3, 1.1)
                freq = rng.uniform(0.006, 0.02)
                phase = rng.uniform(0, 6.28)
                path = QPainterPath(QPointF(0, y0))
                x = 0.0
                while x <= width:
                    path.lineTo(x, y0 + amp * math.sin(x * freq + phase))
                    x += 6
                color = QColor(m.grain)
                color.setAlpha(rng.randrange(m.grain.alpha() // 2, m.grain.alpha()))
                p.setPen(QPen(color, rng.uniform(0.5, 1.1)))
                p.drawPath(path)
            p.restore()
            p.save()
            p.setClipPath(top)
            for _ in range(5):
                y0 = rng.uniform(1, front_y - 1)
                color = QColor(m.grain)
                color.setAlpha(m.grain.alpha() // 3)
                p.setPen(QPen(color, 0.6))
                p.drawLine(QPointF(0, y0), QPointF(width, y0 + rng.uniform(-0.6, 0.6)))
            p.restore()

        p.setPen(QPen(m.edge, 1.0))
        p.drawLine(QPointF(1, front_y + 0.5), QPointF(width - 1, front_y + 0.5))
        p.setPen(QPen(QColor(0, 0, 0, 90), 1.0))
        p.drawLine(QPointF(1, bottom_y - 0.5), QPointF(width - 1, bottom_y - 0.5))
        p.end()
        return pix

    def _paint_grip(self, p: QPainter) -> None:
        cx = self._board_left() + self._board_width() - 9
        p.save()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 165))
        for row in range(self._rows):
            cy = self._base(row) - 4 + BOARD_TOP + BOARD_FRONT / 2
            for dy in (-3.5, 0, 3.5):
                p.drawEllipse(QPointF(cx, cy + dy), 1.1, 1.1)
        p.restore()

    def _paint_update_badge(self, p: QPainter) -> None:
        rect = self._update_badge_rect()
        if rect.isEmpty():
            return
        p.save()
        path = QPainterPath()
        path.addRoundedRect(rect, 11, 11)
        p.fillPath(path, QColor(34, 28, 22, 232))
        p.setPen(QPen(QColor(247, 201, 92, 185), 1.1))
        p.drawPath(path)
        p.setFont(ui_font(11, QFont.Weight.Bold))
        p.setPen(QColor(255, 222, 140))
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter, f"✦ 新版 v{self.update_version}")
        p.restore()

    def _paint_bookend(self, p: QPainter, row: int) -> None:
        """A small iron bookend that follows the last book of the row."""

        row_items = [i for i in self.items if i.row == row and i is not self._drag_item and i.x is not None]
        if not row_items:
            return
        last = row_items[-1]
        x = last.x + last.width_at(last.pull) + 3
        limit = self._board_left() + self._board_width() - 12
        if x + 6 > limit:
            return
        base = self._base(row)
        h = 64.0
        p.save()
        p.setPen(Qt.PenStyle.NoPen)
        shadow = QRadialGradient(QPointF(0, 0), 1.0)
        shadow.setColorAt(0, QColor(0, 0, 0, 110))
        shadow.setColorAt(1, QColor(0, 0, 0, 0))
        p.save()
        p.translate(x + 6, base + 1.5)
        p.scale(14, 3.5)
        p.setBrush(shadow)
        p.drawEllipse(QPointF(0, 0), 1.0, 1.0)
        p.restore()
        plate = QPainterPath()
        plate.moveTo(x, base)
        plate.lineTo(x, base - h + 6)
        plate.quadTo(x, base - h, x + 6, base - h)
        plate.lineTo(x + 6, base)
        plate.closeSubpath()
        grad = QLinearGradient(x, 0, x + 6, 0)
        grad.setColorAt(0, QColor(70, 66, 62))
        grad.setColorAt(0.35, QColor(128, 122, 114))
        grad.setColorAt(1, QColor(38, 35, 33))
        p.fillPath(plate, grad)
        foot = QRectF(x - 1, base - 2.5, 16, 2.5)
        p.setBrush(QColor(44, 41, 38))
        p.drawRoundedRect(foot, 1, 1)
        p.restore()

    # -- books ----------------------------------------------------------------
    def _paint_contact_shadow(self, p: QPainter, item: ShelfItem) -> None:
        if item.x is None:
            return
        width = item.width_at(item.pull)
        cx = item.x + width / 2
        cy = item.base + 1.5
        strength = (1.0 - 0.55 * item.pull) * item.appear
        rx = width / 2 + 4 + item.pull * 6
        ry = 4.0 + item.pull * 3
        grad = QRadialGradient(QPointF(0, 0), 1.0)
        grad.setColorAt(0, QColor(0, 0, 0, int(130 * strength)))
        grad.setColorAt(1, QColor(0, 0, 0, 0))
        p.save()
        p.translate(cx, cy)
        p.scale(rx, ry)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(grad)
        p.drawEllipse(QPointF(0, 0), 1.0, 1.0)
        p.restore()

    def _paint_item(self, p: QPainter, item: ShelfItem, dpr: float, extra_lift: float = 0.0,
                    x: float | None = None, base: float | None = None) -> None:
        if item.x is None:
            return
        x = item.x if x is None else x
        base = item.base if base is None else base
        appear = item.appear
        drop = (1 - appear) ** 3 * 46
        lift = LIFT * item.pull + extra_lift + drop
        p.save()
        p.setOpacity(min(1.0, appear * 1.6))
        self._draw_book(p, item, x, base, lift, dpr)
        p.restore()

    def _draw_book(self, p: QPainter, item: ShelfItem, x: float, base: float, lift: float, dpr: float) -> None:
        spine_q, cover_q, theta = self._faces(item, x, base, lift)
        s = item.size

        if item.ghost:
            pix = self.art.ghost(item.ghost_title, s, dpr, self._ghost_phase)
            if spine_q:
                self._draw_face(p, pix, s.thickness, s.height, spine_q, 0)
            return

        book = item.book
        if book.status == Status.READING:
            self._draw_ribbon(p, spine_q, cover_q)

        if spine_q:
            spine = self.art.spine(book, s, dpr)
            self._draw_face(p, spine, s.thickness, s.height, spine_q, int(150 * math.sin(theta)))
        if cover_q:
            cover = self.art.cover(book, self._cover_resolver(book), s, dpr)
            self._draw_face(p, cover, s.cover_width, s.height, cover_q, int(170 * math.cos(theta) ** 1.4))
            if item.pull > 0.05:
                # glossy highlight sweeping across the cover as it turns
                tf = _quad_transform(s.cover_width, s.height, cover_q)
                if tf is not None:
                    p.save()
                    p.setTransform(tf, True)
                    band = QLinearGradient(0, 0, s.cover_width, 0)
                    pos = 1.2 - item.pull * 1.4
                    band.setColorAt(max(0.0, min(1.0, pos - 0.18)), QColor(255, 255, 255, 0))
                    band.setColorAt(max(0.0, min(1.0, pos)), QColor(255, 255, 255, int(40 * math.sin(theta))))
                    band.setColorAt(max(0.0, min(1.0, pos + 0.18)), QColor(255, 255, 255, 0))
                    path = QPainterPath()
                    path.addRoundedRect(QRectF(0, 0, s.cover_width, s.height), 2.5, 2.5)
                    p.fillPath(path, band)
                    p.restore()

    def _draw_face(self, p: QPainter, pix: QPixmap, w: float, h: float, quad: list[QPointF], shade: int) -> None:
        tf = _quad_transform(w, h, quad)
        if tf is None:
            return
        p.save()
        p.setTransform(tf, True)
        p.drawPixmap(QRectF(0, 0, w, h), pix, QRectF(0, 0, pix.width(), pix.height()))
        if shade > 0:
            path = QPainterPath()
            path.addRoundedRect(QRectF(0, 0, w, h), 2.2, 2.2)
            p.fillPath(path, QColor(8, 6, 4, min(235, shade)))
        p.restore()

    def _draw_ribbon(self, p: QPainter, spine_q, cover_q) -> None:
        if spine_q and (spine_q[1].x() - spine_q[0].x()) > 7:
            cx = (spine_q[0].x() + spine_q[1].x()) / 2 + 3
            top = (spine_q[0].y() + spine_q[1].y()) / 2
        elif cover_q:
            cx = cover_q[0].x() + 14
            top = cover_q[0].y()
        else:
            return
        w, h = 6.0, 15.0
        path = QPainterPath(QPointF(cx - w / 2, top + 6))
        path.lineTo(cx - w / 2, top - h)
        path.lineTo(cx, top - h + 4)
        path.lineTo(cx + w / 2, top - h)
        path.lineTo(cx + w / 2, top + 6)
        path.closeSubpath()
        grad = QLinearGradient(cx - w / 2, 0, cx + w / 2, 0)
        grad.setColorAt(0, RIBBON.darker(135))
        grad.setColorAt(0.45, RIBBON.lighter(118))
        grad.setColorAt(1, RIBBON.darker(150))
        p.fillPath(path, grad)

    def _paint_reflections(self, p: QPainter, row: int, row_items: list[ShelfItem], dpr: float) -> None:
        base = self._base(row)
        height = 46
        layer = QImage(round(self.width() * dpr), round(height * dpr), QImage.Format.Format_ARGB32_Premultiplied)
        layer.setDevicePixelRatio(dpr)
        layer.fill(Qt.GlobalColor.transparent)
        lp = QPainter(layer)
        lp.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        # mirror about the board surface: a point at y maps to (base - y)
        lp.translate(0, base)
        lp.scale(1, -1)
        for item in row_items:
            if item.x is None:
                continue
            lp.save()
            lp.setOpacity(item.appear)
            self._draw_book(lp, item, item.x, item.base, LIFT * item.pull, dpr)
            lp.restore()
        lp.resetTransform()
        lp.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
        fade = QLinearGradient(0, 0, 0, height)
        fade.setColorAt(0, QColor(0, 0, 0, 80))
        fade.setColorAt(1, QColor(0, 0, 0, 0))
        lp.fillRect(QRectF(0, 0, self.width(), height), fade)
        lp.end()
        p.drawImage(QPointF(0, base + BOARD_TOP + BOARD_FRONT - 4), layer)

    def _paint_drag_item(self, p: QPainter, dpr: float) -> None:
        item = self._drag_item
        x = self._drag_pos.x() - self._drag_dx
        base = item.base if item.base is not None else item.tbase
        # shadow under the floating book
        p.save()
        grad = QRadialGradient(QPointF(0, 0), 1.0)
        grad.setColorAt(0, QColor(0, 0, 0, 70))
        grad.setColorAt(1, QColor(0, 0, 0, 0))
        p.translate(x + item.size.thickness / 2, base + 2)
        p.scale(item.size.thickness / 2 + 10, 6)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(grad)
        p.drawEllipse(QPointF(0, 0), 1.0, 1.0)
        p.restore()
        p.save()
        p.translate(x + item.size.thickness / 2, base - 22)
        p.rotate(-4)
        p.translate(-(x + item.size.thickness / 2), -(base - 22))
        self._draw_book(p, item, x, base, 22, dpr)
        p.restore()

    # -- overlays -------------------------------------------------------------
    def _pill(self, p: QPainter, center: QPointF, text: str, size: float = 13, sub: str = "") -> None:
        title_font = ui_font(size, QFont.Weight.DemiBold)
        sub_font = ui_font(size - 2)
        p.setFont(title_font)
        fm = p.fontMetrics()
        w = fm.horizontalAdvance(text)
        h = fm.height()
        sub_w = 0
        if sub:
            p.setFont(sub_font)
            sub_w = p.fontMetrics().horizontalAdvance(sub)
            h += p.fontMetrics().height() + 2
        box_w = max(w, sub_w) + 32
        box = QRectF(center.x() - box_w / 2, center.y() - h / 2 - 8, box_w, h + 16)
        p.setPen(QPen(QColor(255, 255, 255, 40), 1))
        p.setBrush(QColor(24, 22, 20, 200))
        p.drawRoundedRect(box, box.height() / 2 if not sub else 12, box.height() / 2 if not sub else 12)
        p.setFont(title_font)
        p.setPen(QColor(246, 240, 230))
        p.drawText(QRectF(box.left(), box.top() + 8, box.width(), fm.height()), Qt.AlignmentFlag.AlignCenter, text)
        if sub:
            p.setFont(sub_font)
            p.setPen(QColor(246, 240, 230, 150))
            p.drawText(QRectF(box.left(), box.top() + 10 + fm.height(), box.width(), p.fontMetrics().height()),
                       Qt.AlignmentFlag.AlignCenter, sub)

    def _paint_empty_state(self, p: QPainter) -> None:
        base = self._base(0)
        left = self._board_left() + PAD + 18
        pen = QPen(QColor(255, 255, 255, 120), 1.2, Qt.PenStyle.DashLine)
        pen.setDashPattern([4, 4])
        p.setPen(pen)
        p.setBrush(QColor(255, 255, 255, 14))
        x = left
        for w, h in ((30, 150), (24, 132), (38, 164), (26, 140)):
            p.drawRoundedRect(QRectF(x, base - h, w, h), 3, 3)
            x += w + 4
        self._pill(p, QPointF(self._board_left() + self._board_width() / 2 + 60, base - 86),
                   "把 PDF 拖到这里", 14, "它们会变成一排立在书架上的书")

    def _paint_drop_overlay(self, p: QPainter) -> None:
        area = QRectF(self._board_left() + 4, MARGIN + 6, self._board_width() - 8,
                      self._base(self._rows - 1) - MARGIN - 6)
        pen = QPen(QColor(255, 236, 200, 220), 1.6, Qt.PenStyle.DashLine)
        pen.setDashPattern([5, 4])
        p.setPen(pen)
        p.setBrush(QColor(255, 236, 200, 34))
        p.drawRoundedRect(area, 14, 14)
        self._pill(p, area.center(), "松手，放上书架", 14)

    # ============================================================ hovering
    def _set_hover(self, key: str | None) -> None:
        if key == self._hover_key:
            return
        self._hover_key = key
        if key is None:
            self.hoverChanged.emit("", QRect())
        self._kick()

    def _emit_hover_geometry(self) -> None:
        item = next((i for i in self.items if i.key == self._hover_key), None)
        if item is None or item.ghost or item.pull < 0.6:
            return
        rect = self._item_rect(item).toAlignedRect()
        rect.moveTopLeft(self.mapToGlobal(rect.topLeft()))
        self.hoverChanged.emit(item.key, rect)

    def hovered_book_id(self) -> str | None:
        return self._hover_key

    # =============================================================== mouse
    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return super().mousePressEvent(event)
        pos = event.position()
        if self.update_version and self._update_badge_rect().contains(pos):
            self.updateBadgeClicked.emit()
            return
        if self.items and not self.locked and self._in_any_grip(pos):
            self._resizing = True
            return
        item = self.item_at(pos)
        if item is not None and not item.ghost:
            self._press_key = item.key
            self._press_pos = pos
            return
        if not self.locked:
            self._window_drag = event.globalPosition().toPoint() - self.window().frameGeometry().topLeft()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        pos = event.position()
        if self._resizing:
            inner = pos.x() - self._board_left() - 2 * PAD + 6
            self.fixed_width = int(max(96, inner))
            self.relayout()
            return
        if self._window_drag is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.window().move(event.globalPosition().toPoint() - self._window_drag)
            return
        if self._press_key and self._drag_item is None and (pos - self._press_pos).manhattanLength() > 6:
            self._start_drag(pos)
        if self._drag_item is not None:
            self._drag_pos = pos
            self._update_drag_order(pos)
            self._kick()
            return

        item = self.item_at(pos)
        self._set_hover(item.key if item is not None and not item.ghost else None)
        cursor = Qt.CursorShape.PointingHandCursor if item is not None else Qt.CursorShape.ArrowCursor
        if self.update_version and self._update_badge_rect().contains(pos):
            cursor = Qt.CursorShape.PointingHandCursor
        elif self.items and not self.locked and self._in_any_grip(pos):
            cursor = Qt.CursorShape.SizeHorCursor
        self.setCursor(cursor)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return super().mouseReleaseEvent(event)
        if self._resizing:
            self._resizing = False
            self.shelfWidthChanged.emit(self.fixed_width)
        if self._window_drag is not None:
            self._window_drag = None
            self.windowMoved.emit()
        if self._drag_item is not None:
            self._drag_item = None
            self.orderChanged.emit([i.key for i in self.items if not i.ghost])
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            self._kick()
        self._press_key = None

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and not self.locked and self._in_any_grip(event.position()):
            self._resizing = False
            self.fixed_width = 0
            self.relayout()
            self.shelfWidthChanged.emit(0)
            return
        item = self.item_at(event.position())
        if item is not None and not item.ghost and event.button() == Qt.MouseButton.LeftButton:
            self._press_key = None
            self.openRequested.emit(item.key)

    def leaveEvent(self, event) -> None:
        if self._drag_item is None:
            self._set_hover(None)
        self.update()
        super().leaveEvent(event)

    def enterEvent(self, event) -> None:
        self.update()
        super().enterEvent(event)

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:
        item = self.item_at(QPointF(event.pos()))
        key = item.key if item is not None and not item.ghost else ""
        self.contextRequested.emit(key, event.globalPos())

    # ------------------------------------------------------------- reorder
    def _start_drag(self, pos: QPointF) -> None:
        item = next((i for i in self.items if i.key == self._press_key), None)
        if item is None:
            return
        self._drag_item = item
        self._drag_dx = min(item.size.thickness / 2, max(0.0, pos.x() - (item.x or 0)))
        self._drag_pos = pos
        self._set_hover(None)
        self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def _update_drag_order(self, pos: QPointF) -> None:
        dragged = self._drag_item
        others = [i for i in self.items if i is not dragged]
        row = int(max(0, min(self._rows - 1, (pos.y() - MARGIN) // ROW_HEIGHT)))
        index = 0
        for i, item in enumerate(others):
            if item.ghost:
                break
            center = (item.x or 0) + item.size.thickness / 2
            if item.row < row or (item.row == row and center < pos.x()):
                index = i + 1
        new_order = others[:index] + [dragged] + others[index:]
        if [i.key for i in new_order] != [i.key for i in self.items]:
            self.items = new_order
            self.relayout()

    # ========================================================== drag & drop
    @staticmethod
    def pdf_paths(event) -> list[str]:
        mime = event.mimeData()
        if not mime.hasUrls():
            return []
        result = []
        for url in mime.urls():
            if url.isLocalFile():
                path = url.toLocalFile()
                if Path(path).suffix.casefold() == ".pdf" and path not in result:
                    result.append(path)
        return result

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if self.pdf_paths(event):
            event.acceptProposedAction()
            self._drop_active = True
            self.update()
        else:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        if self.pdf_paths(event):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        self._drop_active = False
        self.update()

    def dropEvent(self, event: QDropEvent) -> None:
        paths = self.pdf_paths(event)
        self._drop_active = False
        self.update()
        if paths:
            event.acceptProposedAction()
            self.filesDropped.emit(paths)
