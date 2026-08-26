"""Desktop Library - Step 2 MVP.

The UI remains a frameless, transparent desktop widget. Dropped PDFs are
copied and rendered by a worker thread; the worker deliberately extracts only
the first page for now. Table-of-contents parsing and other metadata can be
added without changing the drop-zone contract.
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

import fitz
from PyQt6.QtCore import QMimeData, QObject, QPoint, Qt, QThread, pyqtSignal, pyqtSlot
from PyQt6.QtGui import (
    QCloseEvent,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDragMoveEvent,
    QDropEvent,
)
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
            document = fitz.open(str(copied_pdf))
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
    """Frameless, transparent desktop widget for the Step 2 MVP."""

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
        self.setMinimumSize(360, 240)
        self.resize(480, 320)

        self.app_dir, self.books_dir, self.covers_dir = ensure_asset_directories()
        self.assets_dir = self.app_dir / "assets"
        self._threads: dict[int, QThread] = {}
        self._workers: dict[int, PdfImportWorker] = {}

        self.drop_zone = PdfDropZone(self)
        self.drop_zone.pdfsDropped.connect(self._start_pdf_imports)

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

    @staticmethod
    def _on_cover_saved(cover_path: str) -> None:
        print(f"Cover saved at: {cover_path}", flush=True)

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
