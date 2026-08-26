"""Desktop Library - Step 1 MVP.

This first scaffold intentionally limits dropped-file handling to logging the
absolute path of each PDF. PDF parsing, copying, and persistence belong to a
later step.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from PyQt6.QtCore import QMimeData, QPoint, Qt, pyqtSignal
from PyQt6.QtGui import QDragEnterEvent, QDragLeaveEvent, QDragMoveEvent, QDropEvent
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)


class PdfDropZone(QFrame):
    """Styled drop target that accepts local PDF files only."""

    pdfsDropped = pyqtSignal(list)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("dropZone")
        self.setAcceptDrops(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._drag_active = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 28, 28, 28)
        layout.setSpacing(8)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        file_marker = QLabel("PDF", self)
        file_marker.setObjectName("fileMarker")
        file_marker.setAlignment(Qt.AlignmentFlag.AlignCenter)
        file_marker.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        file_marker.setFixedSize(64, 64)

        title = QLabel("Drop PDF Here", self)
        title.setObjectName("dropTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        hint = QLabel("PDF files only", self)
        hint.setObjectName("dropHint")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        layout.addWidget(file_marker, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        layout.addWidget(hint)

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


class DesktopLibrary(QWidget):
    """Frameless, transparent desktop widget for the initial MVP."""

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
        self.setMinimumSize(360, 240)
        self.resize(480, 320)

        self.drop_zone = PdfDropZone(self)
        self.drop_zone.pdfsDropped.connect(self._print_dropped_paths)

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
        outer_layout.addWidget(self.drop_zone, 1)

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

            QFrame#dropZone {
                background-color: rgba(22, 29, 43, 208);
                border: 2px dashed rgba(160, 177, 204, 190);
                border-radius: 22px;
            }

            QFrame#dropZone[dragActive="true"] {
                background-color: rgba(25, 74, 96, 220);
                border-color: rgba(113, 219, 246, 245);
            }

            QLabel#fileMarker {
                color: rgba(221, 239, 248, 235);
                background-color: rgba(69, 125, 151, 180);
                border: 1px solid rgba(165, 224, 240, 210);
                border-radius: 32px;
                font-size: 14px;
                font-weight: 700;
                letter-spacing: 1px;
            }

            QLabel#dropTitle {
                color: rgba(247, 250, 253, 245);
                font-size: 24px;
                font-weight: 600;
            }

            QLabel#dropHint {
                color: rgba(195, 207, 223, 205);
                font-size: 13px;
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
            """
        )

    @staticmethod
    def _print_dropped_paths(paths: list[str]) -> None:
        for path in paths:
            print(path, flush=True)

    def _show_context_menu(self, global_position: QPoint) -> None:
        menu = QMenu(self)
        quit_action = menu.addAction("Quit")
        if menu.exec(global_position) is quit_action:
            self.close()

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
        self._print_dropped_paths(paths)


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
