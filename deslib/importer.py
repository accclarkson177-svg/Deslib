"""Background PDF import: hash, copy, render cover, read metadata."""

from __future__ import annotations

import hashlib
import shutil
import threading
import traceback
import uuid
from pathlib import Path

from PyQt6.QtCore import QObject, QRunnable, QThreadPool, pyqtSignal

from .library import Library
from .models import Book
from .pdfmeta import analyze, clean_title

_name_lock = threading.Lock()


def file_digest(path: Path) -> str:
    digest = hashlib.sha1()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()[:16]


def reserve_destination(books_dir: Path, stem: str) -> Path:
    """Create an empty, uniquely named file so parallel imports never clash."""

    safe = "".join("_" if c in '<>:"/\\|?*' else c for c in stem).strip() or "book"
    with _name_lock:
        for n in range(1, 1000):
            name = f"{safe}.pdf" if n == 1 else f"{safe} ({n}).pdf"
            target = books_dir / name
            try:
                with open(target, "xb"):
                    return target
            except FileExistsError:
                continue
    raise OSError("无法为文件分配名称")


class _Signals(QObject):
    started = pyqtSignal(str, str)           # token, title
    finished = pyqtSignal(str, object)       # token, Book
    failed = pyqtSignal(str, str, str)       # token, title, message
    duplicate = pyqtSignal(str, str)         # token, existing book id
    coverReady = pyqtSignal(str, dict)       # book id, metadata


class _ImportTask(QRunnable):
    def __init__(self, token: str, source: Path, library: Library, known_ids: set[str], signals: _Signals) -> None:
        super().__init__()
        self.token = token
        self.source = source
        self.books_dir = library.paths.books
        self.covers_dir = library.paths.covers
        self.known_ids = known_ids
        self.signals = signals

    def run(self) -> None:
        title = clean_title(self.source.stem)
        target: Path | None = None
        copied = False
        try:
            book_id = file_digest(self.source)
            if book_id in self.known_ids:
                self.signals.duplicate.emit(self.token, book_id)
                return

            if self.source.resolve().parent == self.books_dir.resolve():
                target = self.source.resolve()
            else:
                target = reserve_destination(self.books_dir, self.source.stem)
                copied = True
                shutil.copyfile(self.source, target)
            meta = analyze(target, self.covers_dir, book_id)
            book = Book(id=book_id, file_name=target.name, title=title, **meta)
            self.signals.finished.emit(self.token, book)
        except Exception as error:  # noqa: BLE001 - reported to the UI
            traceback.print_exc()
            if copied and target is not None:
                try:
                    target.unlink()
                except OSError:
                    pass
            self.signals.failed.emit(self.token, title, str(error) or error.__class__.__name__)


class _CoverTask(QRunnable):
    def __init__(self, book: Book, library: Library, page: int, signals: _Signals) -> None:
        super().__init__()
        self.book = book
        self.pdf = library.pdf_path(book)
        self.covers_dir = library.paths.covers
        self.page = page
        self.signals = signals

    def run(self) -> None:
        try:
            meta = analyze(self.pdf, self.covers_dir, self.book.id, cover_page=self.page)
            self.signals.coverReady.emit(self.book.id, meta)
        except Exception:  # noqa: BLE001
            traceback.print_exc()


class ImportManager(QObject):
    """Queues imports on a small thread pool and adds results to the library."""

    started = pyqtSignal(str, str)
    finished = pyqtSignal(str, object)
    failed = pyqtSignal(str, str, str)
    duplicate = pyqtSignal(str, str)

    def __init__(self, library: Library, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.library = library
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(2)
        self._signals = _Signals()
        self._signals.finished.connect(self._on_finished)
        self._signals.failed.connect(self._on_failed)
        self._signals.duplicate.connect(self._on_duplicate)
        self._signals.coverReady.connect(self._on_cover_ready)
        self._token_keys: dict[str, str] = {}

    def busy(self) -> bool:
        return bool(self._token_keys)

    def import_files(self, paths: list[str]) -> None:
        for raw in paths:
            source = Path(raw)
            key = str(source.resolve()).casefold()
            if key in self._token_keys.values() or not source.is_file():
                continue
            token = uuid.uuid4().hex
            self._token_keys[token] = key
            self.started.emit(token, clean_title(source.stem))
            self.pool.start(_ImportTask(token, source, self.library, self.library.ids(), self._signals))

    def change_cover(self, book: Book, page: int) -> None:
        self.pool.start(_CoverTask(book, self.library, page, self._signals))

    def wait(self) -> None:
        self.pool.waitForDone(15000)

    def _on_failed(self, token: str, title: str, message: str) -> None:
        self._token_keys.pop(token, None)
        self.failed.emit(token, title, message)

    def _on_duplicate(self, token: str, book_id: str) -> None:
        self._token_keys.pop(token, None)
        self.duplicate.emit(token, book_id)

    def _on_finished(self, token: str, book: Book) -> None:
        self._token_keys.pop(token, None)
        if book.id in self.library:
            # Same content imported twice in parallel: keep the first copy.
            self.library.purge_files(Book(id="__dup__", file_name=book.file_name, title=""))
            self.duplicate.emit(token, book.id)
            return
        self.library.add(book)
        self.finished.emit(token, book)

    def _on_cover_ready(self, book_id: str, meta: dict) -> None:
        book = self.library.get(book_id)
        if book is None:
            return
        old_cover = self.library.cover_path(book)
        self.library.update(book_id, cover_page=meta["cover_page"], cover_file=meta["cover_file"],
                            color=meta["color"], page_ratio=meta["page_ratio"])
        if old_cover.name != meta["cover_file"]:
            try:
                old_cover.unlink()
            except OSError:
                pass
