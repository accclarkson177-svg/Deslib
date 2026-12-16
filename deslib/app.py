"""Application bootstrap: single instance, tray icon, legacy migration."""

from __future__ import annotations

import getpass
import sys

from PyQt6.QtCore import Qt
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon

from . import APP_DISPLAY_NAME, APP_NAME, __version__, autostart
from .importer import ImportManager
from .library import Library
from .paths import DataPaths, legacy_books_dir
from .ui.icon import app_icon
from .ui.theme import ui_font
from .ui.window import LibraryWindow, styled_menu
from .updater import UpdateChecker


def _instance_name() -> str:
    try:
        user = getpass.getuser()
    except Exception:  # noqa: BLE001
        user = "user"
    return f"{APP_NAME}-{user}"


def _already_running() -> bool:
    socket = QLocalSocket()
    socket.connectToServer(_instance_name())
    if socket.waitForConnected(300):
        socket.write(b"show")
        socket.flush()
        socket.waitForBytesWritten(300)
        socket.disconnectFromServer()
        return True
    return False


class DeslibApp:
    def __init__(self, app: QApplication) -> None:
        self.app = app
        self.paths = DataPaths.resolve()
        self.library = Library(self.paths)
        self.settings = self.library.settings
        self.importer = ImportManager(self.library)
        self.updater = UpdateChecker(self.settings, self.save_settings)
        self.window = LibraryWindow(
            self.library, self.importer, self.settings, self.save_settings, self.updater
        )
        self.window.setWindowIcon(app_icon())

        self.server = QLocalServer()
        QLocalServer.removeServer(_instance_name())
        self.server.listen(_instance_name())
        self.server.newConnection.connect(self._on_second_instance)

        self.tray = self._build_tray()
        app.aboutToQuit.connect(self._shutdown)
        if not self.paths.library_file.is_file():
            self.save_settings()
        self._sync_folder_and_cache()
        self._migrate_legacy()
        self.updater.start_background_schedule()

    def save_settings(self) -> None:
        try:
            self.library.save()
        except OSError:
            pass

    def show(self) -> None:
        self.window.show()

    def _build_tray(self) -> QSystemTrayIcon | None:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return None
        tray = QSystemTrayIcon(app_icon(), self.app)
        tray.setToolTip(f"{APP_DISPLAY_NAME} {__version__}")
        menu = styled_menu()
        menu.addAction("显示书架").triggered.connect(self.window.bring_to_front)
        menu.addAction("添加 PDF…").triggered.connect(self.window.add_files_dialog)
        menu.addAction(f"检查更新（v{__version__}）").triggered.connect(
            lambda: self.updater.check(manual=True)
        )
        menu.addSeparator()
        menu.addAction("退出").triggered.connect(self.app.quit)
        tray.setContextMenu(menu)
        tray.activated.connect(
            lambda reason: self.window.bring_to_front()
            if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick)
            else None
        )
        tray.show()
        self._tray_menu = menu
        return tray

    def _on_second_instance(self) -> None:
        connection = self.server.nextPendingConnection()
        if connection is not None:
            connection.readyRead.connect(connection.readAll)
            connection.disconnected.connect(connection.deleteLater)
        self.window.bring_to_front()

    def _sync_folder_and_cache(self) -> None:
        """Index PDFs dropped straight into ``books/`` and heal missing cached covers."""

        indexed_names = {b.file_name.casefold() for b in self.library.books()}
        unindexed = sorted(
            str(p)
            for p in self.paths.books.glob("*.pdf")
            if p.is_file() and p.name.casefold() not in indexed_names
        )
        if unindexed:
            self.importer.import_files(unindexed)
        for book in self.library.books():
            if not book.cover_file or not self.library.cover_path(book).is_file():
                self.importer.change_cover(book, book.cover_page)

    def _migrate_legacy(self) -> None:
        """Import PDFs that v0.1 stored in ``assets/books`` (one time)."""

        if self.settings.legacy_migrated:
            return
        legacy = legacy_books_dir()
        if not legacy.is_dir() or legacy.resolve() == self.paths.books.resolve():
            return
        self.settings.legacy_migrated = True
        self.save_settings()
        pdfs = sorted(str(p) for p in legacy.glob("*.pdf"))
        if pdfs:
            self.importer.import_files(pdfs)

    def _shutdown(self) -> None:
        self.window.flush_pending()
        self.importer.wait()
        self.updater.wait()
        self.save_settings()
        if self.tray is not None:
            self.tray.hide()


def _install_excepthook(log_dir) -> None:
    """Log uncaught exceptions instead of letting PyQt abort the process."""

    import datetime
    import traceback

    log_file = log_dir / "error.log"

    def hook(exc_type, exc, tb) -> None:
        text = "".join(traceback.format_exception(exc_type, exc, tb))
        sys.__stderr__ and sys.__stderr__.write(text)
        try:
            if log_file.exists() and log_file.stat().st_size > 512 * 1024:
                log_file.unlink()
            with open(log_file, "a", encoding="utf-8") as handle:
                handle.write(f"\n[{datetime.datetime.now():%Y-%m-%d %H:%M:%S}] {__version__}\n{text}")
        except OSError:
            pass

    sys.excepthook = hook


def main() -> int:
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_DISPLAY_NAME)
    app.setApplicationVersion(__version__)
    app.setQuitOnLastWindowClosed(False)
    app.setFont(ui_font(13))
    app.setWindowIcon(app_icon())

    if _already_running():
        return 0

    _install_excepthook(DataPaths.resolve().cache)
    deslib = DeslibApp(app)
    deslib.show()
    return app.exec()
