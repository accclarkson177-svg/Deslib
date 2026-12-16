"""The book collection: ``library.json`` plus the copied PDFs and covers."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal

from . import __version__
from .models import Book, Status
from .paths import DataPaths
from .settings import Settings


class Library(QObject):
    """Owns the ordered list of books and persists every change."""

    changed = pyqtSignal()            # order / membership changed
    bookUpdated = pyqtSignal(str)     # a single book's fields changed

    def __init__(self, paths: DataPaths, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.paths = paths
        self._books: dict[str, Book] = {}
        self.settings = Settings()
        self.load()

    @property
    def _backup_file(self) -> Path:
        return self.paths.cache / "library.backup.json"

    # ------------------------------------------------------------------ io
    def load(self) -> None:
        self._books.clear()
        try:
            raw = json.loads(self.paths.library_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raw = {}
        if not isinstance(raw, dict):
            raw = {}
        self.settings = Settings.from_dict(raw.get("settings"))
        for item in raw.get("books", []):
            try:
                book = Book.from_dict(item)
            except TypeError:
                continue
            if self.pdf_path(book).is_file():
                self._books[book.id] = book

        # Upgrade safety: if extracting a new release zip overwrote library.json with an
        # empty template while books/*.pdf and .deslib/library.backup.json still exist,
        # restore the user's saved books, reading statuses, and shelf preferences.
        if not self._books and not raw.get("books") and self._backup_file.is_file():
            try:
                backup = json.loads(self._backup_file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                backup = {}
            if isinstance(backup, dict) and backup.get("books"):
                restored = 0
                for item in backup.get("books", []):
                    try:
                        book = Book.from_dict(item)
                    except TypeError:
                        continue
                    if self.pdf_path(book).is_file():
                        self._books[book.id] = book
                        restored += 1
                if restored:
                    self.settings = Settings.from_dict(backup.get("settings"))
                    self._renumber()
                    self.save()
                    return

        self._renumber()

    def save(self) -> None:
        data = {
            "app": "Deslib",
            "version": 2,
            "app_version": __version__,
            "settings": self.settings.to_dict(),
            "books": [b.to_dict() for b in self.books()],
        }
        serialized = json.dumps(data, ensure_ascii=False, indent=1)
        tmp = self.paths.library_file.with_suffix(".tmp")
        tmp.write_text(serialized, encoding="utf-8")
        os.replace(tmp, self.paths.library_file)
        try:
            btmp = self._backup_file.with_suffix(".tmp")
            btmp.write_text(serialized, encoding="utf-8")
            os.replace(btmp, self._backup_file)
        except OSError:
            pass

    # ------------------------------------------------------------- queries
    def books(self) -> list[Book]:
        return sorted(self._books.values(), key=lambda b: b.order)

    def get(self, book_id: str) -> Book | None:
        return self._books.get(book_id)

    def __contains__(self, book_id: str) -> bool:
        return book_id in self._books

    def __len__(self) -> int:
        return len(self._books)

    def ids(self) -> set[str]:
        return set(self._books)

    def pdf_path(self, book: Book) -> Path:
        return self.paths.books / book.file_name

    def cover_path(self, book: Book) -> Path:
        return self.paths.covers / book.cover_file

    # ----------------------------------------------------------- mutations
    def add(self, book: Book) -> None:
        book.order = len(self._books)
        self._books[book.id] = book
        self.save()
        self.changed.emit()

    def update(self, book_id: str, **values) -> None:
        book = self._books.get(book_id)
        if book is None:
            return
        for key, value in values.items():
            setattr(book, key, value)
        self.save()
        self.bookUpdated.emit(book_id)

    def mark_opened(self, book_id: str) -> None:
        book = self._books.get(book_id)
        if book is None:
            return
        values = {"last_opened": time.time()}
        if book.status == Status.TO_READ:
            values["status"] = Status.READING
        self.update(book_id, **values)

    def reorder(self, ordered_ids: list[str]) -> None:
        for index, book_id in enumerate(ordered_ids):
            if book_id in self._books:
                self._books[book_id].order = index
        self._renumber()
        self.save()
        self.changed.emit()

    def remove(self, book_id: str) -> Book | None:
        """Take a book off the shelf. Files stay until :meth:`purge_files`."""

        book = self._books.pop(book_id, None)
        if book is not None:
            self._renumber()
            self.save()
            self.changed.emit()
        return book

    def restore(self, book: Book) -> None:
        """Undo :meth:`remove` (files must still exist)."""

        order = book.order
        for other in self._books.values():
            if other.order >= order:
                other.order += 1
        self._books[book.id] = book
        self._renumber()
        self.save()
        self.changed.emit()

    def purge_files(self, book: Book) -> None:
        if book.id in self._books:
            return
        for path in (self.pdf_path(book), self.cover_path(book)):
            try:
                if path.is_file():
                    path.unlink()
            except OSError:
                pass

    def _renumber(self) -> None:
        for index, book in enumerate(sorted(self._books.values(), key=lambda b: b.order)):
            book.order = index
