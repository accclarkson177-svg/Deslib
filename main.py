"""Desktop Library - Nexus-style visual bookshelf.

The frameless desktop widget imports PDFs in worker threads, renders their
first pages, and presents the covers on an animated, reflective desktop dock.
"""

from __future__ import annotations

import hashlib
import math
import os
import shutil
import sys
from pathlib import Path

import pymupdf
from PyQt6.QtCore import (
    QEvent,
    QMimeData,
    QObject,
    QPoint,
    QRectF,
    QTimer,
    Qt,
    QThread,
    QUrl,
    pyqtSignal,
    pyqtSlot,
)
from PyQt6.QtGui import (
    QColor,
    QCloseEvent,
    QContextMenuEvent,
    QCursor,
    QDesktopServices,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDragMoveEvent,
    QDropEvent,
    QEnterEvent,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPen,
    QPixmap,
    QPolygon,
    QTransform,
)
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QScrollArea,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

if sys.platform == "win32":
    import winreg
else:
    winreg = None


def get_app_dir() -> Path:
    """Return the directory containing the script or packaged executable.

    PyInstaller sets ``sys.frozen`` and runs the application from the
    executable path. In normal Python execution, assets should live beside
    this source file instead of depending on the process working directory.
    """

    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def ensure_asset_directories() -> tuple[Path, Path, Path]:
    """Create and return the app, books, and covers locations."""

    app_dir = get_app_dir()
    assets_dir = app_dir / "assets"
    books_dir = assets_dir / "books"
    covers_dir = assets_dir / "covers"

    books_dir.mkdir(parents=True, exist_ok=True)
    covers_dir.mkdir(parents=True, exist_ok=True)
    return app_dir, books_dir, covers_dir


class PdfImportWorker(QObject):
    """Copy one PDF and render its first page away from the UI thread."""

    completed = pyqtSignal(str)
    failed = pyqtSignal(str, str)
    finished = pyqtSignal()

    def __init__(
        self,
        source_path: str,
        books_dir: Path,
        covers_dir: Path,
    ) -> None:
        super().__init__()
        self.source_path = source_path
        self.books_dir = books_dir
        self.covers_dir = covers_dir

    @pyqtSlot()
    def run(self) -> None:
        """Copy the source PDF and save a PNG rendered from page 0."""

        try:
            source = Path(os.path.abspath(self.source_path))
            self.books_dir.mkdir(parents=True, exist_ok=True)
            self.covers_dir.mkdir(parents=True, exist_ok=True)

            copied_pdf = self.books_dir / source.name
            if source.resolve() != copied_pdf.resolve():
                # Keep the original filename so the cover can use its stem.
                shutil.copy2(source, copied_pdf)

            cover_path = self.covers_dir / f"{copied_pdf.stem}.png"
            document = pymupdf.open(str(copied_pdf))
            try:
                if document.page_count == 0:
                    raise ValueError("PDF has no pages")

                page = document.load_page(0)
                pixmap = page.get_pixmap(alpha=False)
                pixmap.save(str(cover_path))
            finally:
                document.close()

            self.completed.emit(str(cover_path.resolve()))
        except Exception as error:  # Report failures without terminating the thread.
            self.failed.emit(self.source_path, str(error))
        finally:
            self.finished.emit()


class PdfDropZone(QFrame):
    """Styled drop target that accepts local PDF files only."""

    pdfsDropped = pyqtSignal(list)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("dropZone")
        self.setAcceptDrops(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._drag_active = False

        layout = QHBoxLayout(self)
        layout.setContentsMargins(24, 6, 24, 6)
        layout.setSpacing(0)

        title = QLabel("Drag & Drop PDFs Here", self)
        title.setObjectName("dropTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        layout.addWidget(title, 1)

    @staticmethod
    def pdf_paths(mime_data: QMimeData) -> list[str]:
        """Return normalized absolute paths for local URLs ending in ``.pdf``."""

        if not mime_data.hasUrls():
            return []

        paths: list[str] = []
        for url in mime_data.urls():
            if not url.isLocalFile():
                continue

            raw_path = url.toLocalFile()
            if not raw_path or Path(raw_path).suffix.casefold() != ".pdf":
                continue

            absolute_path = os.path.abspath(os.path.normpath(raw_path))
            if absolute_path not in paths:
                paths.append(absolute_path)

        return paths

    def _set_drag_active(self, active: bool) -> None:
        if active == self._drag_active:
            return

        self._drag_active = active
        self.setProperty("dragActive", active)
        # Re-polish so the dynamic QSS selector updates immediately.
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if self.pdf_paths(event.mimeData()):
            self._set_drag_active(True)
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        if self.pdf_paths(event.mimeData()):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        self._set_drag_active(False)
        event.accept()

    def dropEvent(self, event: QDropEvent) -> None:
        paths = self.pdf_paths(event.mimeData())
        self._set_drag_active(False)

        if not paths:
            event.ignore()
            return

        event.acceptProposedAction()
        self.pdfsDropped.emit(paths)


class CoverPreview(QWidget):
    """Frameless hover window showing only the unaltered cover image."""

    MAX_WIDTH = 280
    MAX_HEIGHT = 400

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.ToolTip | Qt.WindowType.FramelessWindowHint,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.cover_label = QLabel(self)
        self.cover_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.cover_label)

    def show_cover(self, cover_path: Path, anchor: QWidget) -> None:
        cover = QPixmap(str(cover_path))
        if cover.isNull():
            return

        displayed = cover.scaled(
            self.MAX_WIDTH,
            self.MAX_HEIGHT,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.cover_label.setPixmap(displayed)
        self.cover_label.setFixedSize(displayed.size())
        self.setFixedSize(displayed.size())

        position = anchor.mapToGlobal(QPoint(anchor.width() + 12, -40))
        screen = anchor.screen() or QApplication.primaryScreen()
        if screen is not None:
            available = screen.availableGeometry()
            x = position.x()
            y = position.y()
            if x + self.width() > available.right():
                x = anchor.mapToGlobal(QPoint(-self.width() - 12, -40)).x()
            x = max(available.left(), min(x, available.right() - self.width()))
            y = max(available.top(), min(y, available.bottom() - self.height()))
            position = QPoint(x, y)

        self.move(position)
        self.show()
        self.raise_()


class BookWidget(QWidget):
    """A painted physical book spine with a reflected shelf image."""

    openRequested = pyqtSignal(str)
    contextMenuRequested = pyqtSignal(QPoint)
    cursorMoved = pyqtSignal(QPoint)

    SPINE_WIDTH = 40
    SPINE_HEIGHT = 180
    SLOT_WIDTH = 43
    MAX_SCALE = 1.75
    DOCK_HEIGHT = 390
    SHELF_Y = 322
    REFLECTION_HEIGHT = 64

    def __init__(self, cover_path: Path, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.cover_path = cover_path.resolve()
        self._pressed = False
        self._spine_scale = 1.0
        self._preview = CoverPreview()
        self.destroyed.connect(self._preview.close)
        self.setObjectName("bookWidget")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMouseTracking(True)
        self.setFixedSize(self.SLOT_WIDTH, self.DOCK_HEIGHT)
        self.setToolTip(self.cover_path.stem)
        self.set_cover(cover_path)

    def set_cover(self, cover_path: Path) -> None:
        self.cover_path = cover_path.resolve()
        self.setToolTip(self.cover_path.stem)
        if self._preview.isVisible():
            self._preview.show_cover(self.cover_path, self)
        self.update()

    def spine_scale(self) -> float:
        return self._spine_scale

    def set_spine_scale(self, scale: float) -> None:
        self._spine_scale = max(1.0, min(self.MAX_SCALE, scale))
        self.setFixedWidth(round(self.SLOT_WIDTH * self._spine_scale))
        self.update()

    def _spine_colors(self) -> tuple[QColor, QColor, QColor]:
        digest = hashlib.sha256(self.cover_path.stem.encode("utf-8")).digest()
        hue = int.from_bytes(digest[:2], "big") % 360
        saturation = 125 + digest[2] % 56
        value = 120 + digest[3] % 56
        center = QColor.fromHsv(hue, saturation, value)
        return center.darker(175), center.lighter(128), center.darker(155)

    def _paint_spine(self) -> QPixmap:
        spine_width = round(self.SPINE_WIDTH * self._spine_scale)
        spine_height = round(self.SPINE_HEIGHT * self._spine_scale)
        spine = QPixmap(spine_width, spine_height)
        spine.fill(Qt.GlobalColor.transparent)
        painter = QPainter(spine)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(1, 1, spine_width - 2, spine_height - 2)
        left, center, right = self._spine_colors()
        curve = QLinearGradient(rect.left(), 0, rect.right(), 0)
        curve.setColorAt(0.0, left.darker(120))
        curve.setColorAt(0.12, left)
        curve.setColorAt(0.48, center)
        curve.setColorAt(0.72, center.darker(108))
        curve.setColorAt(1.0, right.darker(125))
        painter.setPen(QPen(QColor(230, 235, 235, 105), 1))
        painter.setBrush(curve)
        painter.drawRoundedRect(rect, 3, 3)

        painter.setPen(QPen(QColor(255, 255, 255, 48), 1))
        highlight_x = max(5, round(6 * self._spine_scale))
        painter.drawLine(highlight_x, 8, highlight_x, spine_height - 8)
        painter.setPen(QPen(QColor(0, 0, 0, 75), 1))
        painter.drawLine(spine_width - 5, 7, spine_width - 5, spine_height - 7)

        font = painter.font()
        font.setFamily("Microsoft YaHei UI")
        font.setPixelSize(max(10, round(11 * self._spine_scale)))
        font.setBold(True)
        painter.setFont(font)
        line_height = painter.fontMetrics().height()
        max_characters = max(1, (spine_height - 28) // line_height)
        title = self.cover_path.stem
        if len(title) > max_characters:
            title = title[: max(1, max_characters - 1)] + "."

        text_y = 14
        painter.setPen(QColor(250, 250, 244, 235))
        for character in title:
            painter.drawText(
                QRectF(5, text_y, spine_width - 10, line_height),
                Qt.AlignmentFlag.AlignCenter,
                character,
            )
            text_y += line_height

        painter.end()
        return spine

    @staticmethod
    def _reflection_for(spine: QPixmap, height: int) -> QPixmap:
        flipped = spine.transformed(
            QTransform().scale(1, -1),
            Qt.TransformationMode.SmoothTransformation,
        )
        reflection = QPixmap(spine.width(), height)
        reflection.fill(Qt.GlobalColor.transparent)
        painter = QPainter(reflection)
        painter.drawPixmap(0, 0, flipped)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
        fade = QLinearGradient(0, 0, 0, height)
        fade.setColorAt(0.0, QColor(255, 255, 255, 92))
        fade.setColorAt(0.42, QColor(255, 255, 255, 38))
        fade.setColorAt(1.0, QColor(255, 255, 255, 0))
        painter.fillRect(reflection.rect(), fade)
        painter.end()
        return reflection

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        spine = self._paint_spine()
        x = (self.width() - spine.width()) // 2
        y = self.SHELF_Y - spine.height()
        painter.drawPixmap(x, y, spine)
        reflection_height = min(
            self.REFLECTION_HEIGHT,
            self.DOCK_HEIGHT - self.SHELF_Y - 4,
        )
        reflection = self._reflection_for(spine, reflection_height)
        painter.drawPixmap(x, self.SHELF_Y + 3, reflection)

    def enterEvent(self, event: QEnterEvent) -> None:
        self._preview.show_cover(self.cover_path, self)
        self.cursorMoved.emit(QCursor.pos())
        super().enterEvent(event)

    def leaveEvent(self, event: QEvent) -> None:
        self._pressed = False
        self._preview.hide()
        super().leaveEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        self.cursorMoved.emit(event.globalPosition().toPoint())
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._pressed = True
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        should_open = (
            self._pressed
            and event.button() == Qt.MouseButton.LeftButton
            and self.rect().contains(event.position().toPoint())
        )
        self._pressed = False
        if should_open:
            self.openRequested.emit(str(self.cover_path))
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:
        self._preview.hide()
        self.contextMenuRequested.emit(event.globalPos())
        event.accept()


class DockSurface(QWidget):
    """Horizontal dock plane painted behind cover reflections."""

    cursorMoved = pyqtSignal(QPoint)
    cursorExited = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("dockSurface")
        self.setMinimumHeight(BookWidget.DOCK_HEIGHT)
        self.setAutoFillBackground(False)
        self.setMouseTracking(True)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        self.cursorMoved.emit(event.globalPosition().toPoint())
        super().mouseMoveEvent(event)

    def leaveEvent(self, event: QEvent) -> None:
        self.cursorExited.emit()
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        shelf_y = BookWidget.SHELF_Y

        plane = QLinearGradient(0, shelf_y, 0, self.height())
        plane.setColorAt(0.0, QColor(225, 238, 242, 62))
        plane.setColorAt(0.18, QColor(107, 128, 137, 35))
        plane.setColorAt(1.0, QColor(9, 14, 20, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(plane)
        painter.drawPolygon(
            QPolygon(
                [
                QPoint(10, shelf_y),
                QPoint(self.width() - 10, shelf_y),
                QPoint(self.width(), self.height()),
                QPoint(0, self.height()),
                ]
            )
        )

        edge = QLinearGradient(0, 0, self.width(), 0)
        edge.setColorAt(0.0, QColor(255, 255, 255, 15))
        edge.setColorAt(0.12, QColor(255, 255, 255, 180))
        edge.setColorAt(0.5, QColor(225, 245, 250, 225))
        edge.setColorAt(0.88, QColor(255, 255, 255, 180))
        edge.setColorAt(1.0, QColor(255, 255, 255, 15))
        painter.setPen(QPen(edge, 1.5))
        painter.drawLine(8, shelf_y, self.width() - 8, shelf_y)
        painter.setPen(QPen(QColor(0, 0, 0, 95), 1))
        painter.drawLine(12, shelf_y + 3, self.width() - 12, shelf_y + 3)


class BookshelfScrollArea(QScrollArea):
    """Transparent scroll surface that accepts PDF drops across the shelf."""

    pdfsDropped = pyqtSignal(list)
    dragActiveChanged = pyqtSignal(bool)
    contextMenuRequested = pyqtSignal(QPoint)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("bookshelfScroll")
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)
        self.viewport().setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.viewport().customContextMenuRequested.connect(
            lambda position: self.contextMenuRequested.emit(
                self.viewport().mapToGlobal(position)
            )
        )

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if PdfDropZone.pdf_paths(event.mimeData()):
            self.dragActiveChanged.emit(True)
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        if PdfDropZone.pdf_paths(event.mimeData()):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        self.dragActiveChanged.emit(False)
        event.accept()

    def dropEvent(self, event: QDropEvent) -> None:
        paths = PdfDropZone.pdf_paths(event.mimeData())
        self.dragActiveChanged.emit(False)
        if not paths:
            event.ignore()
            return

        event.acceptProposedAction()
        self.pdfsDropped.emit(paths)


class DesktopLibrary(QWidget):
    """Frameless, transparent desktop widget for the visual bookshelf."""

    _STARTUP_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
    _STARTUP_VALUE_NAME = "DesktopLibrary"

    _WINDOW_FLAGS = (
        Qt.WindowType.FramelessWindowHint
        | Qt.WindowType.WindowStaysOnBottomHint
        | Qt.WindowType.Tool
    )

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("libraryRoot")
        self.setWindowTitle("Desktop Library")
        self.setWindowFlags(self._WINDOW_FLAGS)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setAutoFillBackground(False)
        self.setAcceptDrops(True)
        self.setMinimumSize(620, 500)
        screen = QApplication.primaryScreen()
        default_width = 960
        default_height = 520
        if screen is not None:
            available = screen.availableGeometry()
            default_width = max(720, round(available.width() * 0.8))
            default_height = min(560, max(520, round(available.height() * 0.62)))
        self.resize(default_width, default_height)

        self.app_dir, self.books_dir, self.covers_dir = ensure_asset_directories()
        self.assets_dir = self.app_dir / "assets"
        self._threads: dict[int, QThread] = {}
        self._workers: dict[int, PdfImportWorker] = {}
        self._book_widgets: dict[str, BookWidget] = {}
        self._drag_offset: QPoint | None = None
        self._dock_cursor_global: QPoint | None = None
        self._dock_focus_position: float | None = None
        self._dock_animation_timer = QTimer(self)
        self._dock_animation_timer.setInterval(16)
        self._dock_animation_timer.timeout.connect(self._animate_dock_wave)

        self.drop_zone = PdfDropZone(self)
        self.drop_zone.pdfsDropped.connect(self._start_pdf_imports)
        self.drop_zone.setFixedSize(420, 38)

        self.shelf_content = DockSurface(self)
        self.shelf_content.setObjectName("shelfContent")
        self.shelf_content.setAcceptDrops(False)
        self.shelf_content.cursorMoved.connect(self._track_dock_cursor)
        self.shelf_content.cursorExited.connect(self._clear_dock_cursor)
        self.books_layout = QHBoxLayout(self.shelf_content)
        self.books_layout.setContentsMargins(28, 0, 28, 0)
        self.books_layout.setSpacing(1)
        self.books_layout.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom
        )

        self.scroll_area = BookshelfScrollArea(self)
        self.scroll_area.setMinimumHeight(BookWidget.DOCK_HEIGHT + 8)
        self.scroll_area.setWidget(self.shelf_content)
        self.scroll_area.pdfsDropped.connect(self._start_pdf_imports)
        self.scroll_area.dragActiveChanged.connect(self.drop_zone._set_drag_active)
        self.scroll_area.contextMenuRequested.connect(self._show_context_menu)
        self.scroll_area.viewport().installEventFilter(self)
        self.shelf_content.installEventFilter(self)
        self.drop_zone.installEventFilter(self)

        self.close_button = QToolButton(self)
        self.close_button.setObjectName("closeButton")
        self.close_button.setText("X")
        self.close_button.setToolTip("Close")
        self.close_button.setAccessibleName("Close application")
        self.close_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_button.setFixedSize(30, 30)
        self.close_button.clicked.connect(self.close)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(18, 14, 18, 18)
        outer_layout.setSpacing(8)

        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(0, 0, 0, 0)
        toolbar.addStretch(1)
        toolbar.addWidget(self.close_button)

        outer_layout.addLayout(toolbar)
        outer_layout.addWidget(self.scroll_area, 1)
        outer_layout.addWidget(
            self.drop_zone,
            alignment=Qt.AlignmentFlag.AlignHCenter,
        )

        # Allow a Quit action even when the small close control is inconvenient.
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(
            lambda position: self._show_context_menu(self.mapToGlobal(position))
        )
        self.drop_zone.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.drop_zone.customContextMenuRequested.connect(
            lambda position: self._show_context_menu(self.drop_zone.mapToGlobal(position))
        )

        self.setStyleSheet(
            """
            QWidget#libraryRoot {
                background: transparent;
            }

            QScrollArea#bookshelfScroll,
            QScrollArea#bookshelfScroll > QWidget > QWidget,
            QWidget#shelfContent,
            QWidget#dockSurface {
                background: transparent;
                border: none;
            }

            QScrollBar:horizontal {
                background: transparent;
                height: 8px;
                margin: 2px;
            }

            QScrollBar::handle:horizontal {
                background: rgba(160, 177, 204, 115);
                border-radius: 4px;
                min-width: 28px;
            }

            QScrollBar::add-line:horizontal,
            QScrollBar::sub-line:horizontal,
            QScrollBar::add-page:horizontal,
            QScrollBar::sub-page:horizontal {
                background: transparent;
                width: 0px;
            }

            QFrame#dropZone {
                background-color: rgba(19, 26, 37, 178);
                border: 1px solid rgba(210, 226, 236, 105);
                border-radius: 19px;
            }

            QFrame#dropZone[dragActive="true"] {
                background-color: rgba(32, 91, 111, 225);
                border-color: rgba(113, 219, 246, 245);
            }

            QLabel#dropTitle {
                color: rgba(229, 238, 246, 225);
                background: transparent;
                font-size: 13px;
                font-weight: 500;
            }

            QWidget#bookWidget {
                background: transparent;
            }

            QToolButton#closeButton {
                color: rgba(226, 233, 243, 220);
                background-color: rgba(22, 29, 43, 170);
                border: 1px solid rgba(160, 177, 204, 170);
                border-radius: 15px;
                font-size: 12px;
                font-weight: 700;
            }

            QToolButton#closeButton:hover {
                color: white;
                background-color: rgba(166, 65, 75, 225);
                border-color: rgba(255, 190, 195, 235);
            }

            QMenu {
                color: rgba(239, 245, 252, 240);
                background-color: rgba(22, 29, 43, 245);
                border: 1px solid rgba(160, 177, 204, 170);
                padding: 4px;
            }

            QMenu::item {
                padding: 7px 22px 7px 12px;
                border-radius: 5px;
            }

            QMenu::item:selected {
                background-color: rgba(69, 125, 151, 210);
            }
            """
        )

        self._load_existing_covers()
        QTimer.singleShot(0, self._sync_books_without_covers)

    @staticmethod
    def _cover_key(cover_path: Path) -> str:
        return cover_path.stem.casefold()

    def _load_existing_covers(self) -> None:
        """Populate the shelf from PNG covers already stored on disk."""

        covers = sorted(
            (
                path
                for path in self.covers_dir.iterdir()
                if path.is_file() and path.suffix.casefold() == ".png"
            ),
            key=lambda path: path.name.casefold(),
        )
        for cover_path in covers:
            self._add_or_update_book(cover_path, refresh=False)
        self._refresh_shelf()

    @pyqtSlot()
    def _sync_books_without_covers(self) -> None:
        """Generate covers for PDFs manually added to ``assets/books``."""

        covered_stems = {
            path.stem.casefold()
            for path in self.covers_dir.iterdir()
            if path.is_file() and path.suffix.casefold() == ".png"
        }
        missing_cover_pdfs = sorted(
            (
                path.resolve()
                for path in self.books_dir.iterdir()
                if path.is_file()
                and path.suffix.casefold() == ".pdf"
                and path.stem.casefold() not in covered_stems
            ),
            key=lambda path: path.name.casefold(),
        )

        if missing_cover_pdfs:
            self._start_pdf_imports([str(path) for path in missing_cover_pdfs])

    def _add_or_update_book(self, cover_path: str | Path, refresh: bool = True) -> None:
        """Insert a new book spine, or refresh the spine with the same stem."""

        path = Path(cover_path).resolve()
        if path.suffix.casefold() != ".png" or not path.is_file():
            return

        key = self._cover_key(path)
        existing = self._book_widgets.get(key)
        if existing is not None:
            existing.set_cover(path)
        else:
            book = BookWidget(path, self.shelf_content)
            book.openRequested.connect(self._open_book_for_cover)
            book.contextMenuRequested.connect(self._show_context_menu)
            book.cursorMoved.connect(self._track_dock_cursor)
            self._book_widgets[key] = book

        if refresh:
            self._refresh_shelf()

    def _clear_shelf_layout(self) -> None:
        while self.books_layout.count():
            self.books_layout.takeAt(0)

    def _refresh_shelf(self) -> None:
        """Lay every spine left-to-right on the shared shelf surface."""

        self._clear_shelf_layout()
        for book in self._book_widgets.values():
            book.show()
            self.books_layout.addWidget(
                book,
                alignment=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom,
            )
        self.books_layout.addStretch(1)

    @pyqtSlot(QPoint)
    def _track_dock_cursor(self, global_position: QPoint) -> None:
        self._dock_cursor_global = global_position
        local_x = self.shelf_content.mapFromGlobal(global_position).x()
        books = tuple(self._book_widgets.values())
        if books:
            centers = [book.geometry().center().x() for book in books]
            if local_x <= centers[0]:
                self._dock_focus_position = 0.0
            elif local_x >= centers[-1]:
                self._dock_focus_position = float(len(centers) - 1)
            else:
                for index, (left, right) in enumerate(zip(centers, centers[1:])):
                    if left <= local_x <= right:
                        fraction = (local_x - left) / max(1, right - left)
                        self._dock_focus_position = index + fraction
                        break
        if not self._dock_animation_timer.isActive():
            self._dock_animation_timer.start()

    @pyqtSlot()
    def _clear_dock_cursor(self) -> None:
        cursor_position = QCursor.pos()
        local_position = self.shelf_content.mapFromGlobal(cursor_position)
        if self.shelf_content.rect().contains(local_position):
            self._dock_cursor_global = cursor_position
            return

        self._dock_cursor_global = None
        self._dock_focus_position = None
        if not self._dock_animation_timer.isActive():
            self._dock_animation_timer.start()

    @pyqtSlot()
    def _animate_dock_wave(self) -> None:
        books = tuple(self._book_widgets.values())
        if not books:
            self._dock_animation_timer.stop()
            return

        focus_position = self._dock_focus_position

        settled = True
        maximum_delta = BookWidget.MAX_SCALE - 1.0
        for index, book in enumerate(books):
            target = 1.0
            if focus_position is not None:
                shelf_distance = (
                    abs(index - focus_position)
                    * (BookWidget.SLOT_WIDTH + self.books_layout.spacing())
                )
                influence = math.exp(-1.35 * (shelf_distance / 65.0) ** 2)
                target += maximum_delta * influence

            current = book.spine_scale()
            difference = target - current
            if abs(difference) <= 0.003:
                new_scale = target
            else:
                new_scale = current + difference * 0.24
                settled = False
            book.set_spine_scale(new_scale)

        if settled:
            self._dock_animation_timer.stop()

    def _find_pdf_for_cover(self, cover_path: Path) -> Path | None:
        expected = self.books_dir / f"{cover_path.stem}.pdf"
        if expected.is_file():
            return expected.resolve()

        wanted_stem = cover_path.stem.casefold()
        for pdf_path in self.books_dir.iterdir():
            if (
                pdf_path.is_file()
                and pdf_path.suffix.casefold() == ".pdf"
                and pdf_path.stem.casefold() == wanted_stem
            ):
                return pdf_path.resolve()
        return None

    @pyqtSlot(str)
    def _open_book_for_cover(self, cover_path: str) -> None:
        pdf_path = self._find_pdf_for_cover(Path(cover_path))
        if pdf_path is None:
            print(f"PDF not found for cover: {cover_path}", flush=True)
            return

        try:
            if sys.platform == "win32":
                os.startfile(str(pdf_path))
            else:
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(pdf_path)))
        except OSError as error:
            print(f"Could not open PDF '{pdf_path}': {error}", flush=True)

    def _start_pdf_imports(self, paths: list[str]) -> None:
        """Start one worker thread per dropped PDF."""

        for source_path in paths:
            thread = QThread(self)
            worker = PdfImportWorker(source_path, self.books_dir, self.covers_dir)
            worker.moveToThread(thread)

            thread.started.connect(worker.run)
            worker.completed.connect(self._on_cover_saved)
            worker.failed.connect(self._on_import_failed)
            worker.finished.connect(thread.quit)
            worker.finished.connect(worker.deleteLater)

            job_id = id(thread)
            self._threads[job_id] = thread
            self._workers[job_id] = worker

            thread.finished.connect(thread.deleteLater)
            thread.finished.connect(lambda job_id=job_id: self._cleanup_job(job_id))
            thread.start()

    def _cleanup_job(self, job_id: int) -> None:
        self._workers.pop(job_id, None)
        self._threads.pop(job_id, None)

    @pyqtSlot(str)
    def _on_cover_saved(self, cover_path: str) -> None:
        print(f"Cover saved at: {cover_path}", flush=True)
        self._add_or_update_book(cover_path)

    @staticmethod
    def _on_import_failed(source_path: str, error: str) -> None:
        print(f"Could not process PDF '{source_path}': {error}", flush=True)

    def _startup_command(self) -> str:
        """Build the command stored in the Windows Startup registry value."""

        executable = Path(sys.executable).resolve()
        if getattr(sys, "frozen", False):
            return f'"{executable}"'

        script_path = Path(__file__).resolve()
        return f'"{executable}" "{script_path}"'

    def auto_start_enabled(self) -> bool:
        """Return whether the Desktop Library Startup value is present."""

        if winreg is None:
            return False

        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                self._STARTUP_KEY,
                0,
                winreg.KEY_READ,
            ) as key:
                value, _ = winreg.QueryValueEx(key, self._STARTUP_VALUE_NAME)
        except (FileNotFoundError, OSError):
            return False

        return bool(value)

    def toggle_auto_start(self, enable: bool) -> bool:
        """Add or remove this application from the current user's Startup key."""

        if winreg is None:
            print("Auto-start is only available on Windows.", flush=True)
            return False

        if enable:
            with winreg.CreateKeyEx(
                winreg.HKEY_CURRENT_USER,
                self._STARTUP_KEY,
                0,
                winreg.KEY_SET_VALUE,
            ) as key:
                winreg.SetValueEx(
                    key,
                    self._STARTUP_VALUE_NAME,
                    0,
                    winreg.REG_SZ,
                    self._startup_command(),
                )
        else:
            try:
                with winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    self._STARTUP_KEY,
                    0,
                    winreg.KEY_SET_VALUE,
                ) as key:
                    winreg.DeleteValue(key, self._STARTUP_VALUE_NAME)
            except FileNotFoundError:
                pass

        return True

    def _show_context_menu(self, global_position: QPoint) -> None:
        menu = QMenu(self)
        auto_start_enabled = self.auto_start_enabled()
        auto_start_action = menu.addAction(
            "Disable Auto-Start" if auto_start_enabled else "Enable Auto-Start"
        )
        menu.addSeparator()
        quit_action = menu.addAction("Quit")

        selected_action = menu.exec(global_position)
        if selected_action == auto_start_action:
            try:
                self.toggle_auto_start(not auto_start_enabled)
            except OSError as error:
                print(f"Could not update auto-start: {error}", flush=True)
        elif selected_action == quit_action:
            self.close()

    def _begin_window_drag(self, event: QMouseEvent) -> bool:
        if event.button() != Qt.MouseButton.LeftButton:
            return False
        self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        event.accept()
        return True

    def _continue_window_drag(self, event: QMouseEvent) -> bool:
        if (
            self._drag_offset is None
            or not event.buttons() & Qt.MouseButton.LeftButton
        ):
            return False
        self.move(event.globalPosition().toPoint() - self._drag_offset)
        event.accept()
        return True

    def _end_window_drag(self, event: QMouseEvent) -> bool:
        if self._drag_offset is None or event.button() != Qt.MouseButton.LeftButton:
            return False
        self._drag_offset = None
        event.accept()
        return True

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.MouseButtonPress:
            return self._begin_window_drag(event)
        if event.type() == QEvent.Type.MouseMove:
            return self._continue_window_drag(event)
        if event.type() == QEvent.Type.MouseButtonRelease:
            return self._end_window_drag(event)
        return super().eventFilter(watched, event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if not self._begin_window_drag(event):
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if not self._continue_window_drag(event):
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if not self._end_window_drag(event):
            super().mouseReleaseEvent(event)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if PdfDropZone.pdf_paths(event.mimeData()):
            self.drop_zone._set_drag_active(True)
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        if PdfDropZone.pdf_paths(event.mimeData()):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        self.drop_zone._set_drag_active(False)
        event.accept()

    def dropEvent(self, event: QDropEvent) -> None:
        paths = PdfDropZone.pdf_paths(event.mimeData())
        self.drop_zone._set_drag_active(False)

        if not paths:
            event.ignore()
            return

        event.acceptProposedAction()
        self._start_pdf_imports(paths)

    def closeEvent(self, event: QCloseEvent) -> None:
        """Let active import workers finish before their QThreads are destroyed."""

        for book in self._book_widgets.values():
            book._preview.hide()

        active_threads = tuple(self._threads.values())
        for thread in active_threads:
            thread.quit()
        for thread in active_threads:
            thread.wait()

        super().closeEvent(event)


def _center_on_primary_screen(widget: QWidget) -> None:
    screen = QApplication.primaryScreen()
    if screen is None:
        return

    available_geometry = screen.availableGeometry()
    frame_geometry = widget.frameGeometry()
    frame_geometry.moveCenter(available_geometry.center())
    widget.move(frame_geometry.topLeft())


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Desktop Library")

    window = DesktopLibrary()
    _center_on_primary_screen(window)
    window.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
