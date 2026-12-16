"""File-system locations for both source runs and PyInstaller builds.

Portable layout (default for the packaged exe)::

    Deslib.exe
    Uninstall.exe
    library.json        <- the local mapping: books, order, status, settings
    books/              <- copied PDFs
    .deslib/            <- hidden cache: rendered covers, error log

* ``DESLIB_DATA_DIR`` overrides the location (dev / tests).
* Running from source stores data in ``<project>/userdata`` (git-ignored).
* If the exe folder is not writable (e.g. Program Files) we fall back to
  ``%LOCALAPPDATA%\\Deslib``.
"""

from __future__ import annotations

import os
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path

from . import APP_NAME


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def app_dir() -> Path:
    """Directory of the exe (frozen) or of the project root (source)."""

    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def resource_dir() -> Path:
    """Directory holding bundled read-only resources."""

    bundle = getattr(sys, "_MEIPASS", None)
    return Path(bundle) if bundle else app_dir()


def _writable(folder: Path) -> bool:
    try:
        folder.mkdir(parents=True, exist_ok=True)
        probe = folder / f".write-test-{uuid.uuid4().hex}"
        probe.write_bytes(b"")
        probe.unlink()
        return True
    except OSError:
        return False


def _hide(path: Path) -> None:
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.kernel32.SetFileAttributesW(str(path), 0x02)  # FILE_ATTRIBUTE_HIDDEN
        except Exception:  # noqa: BLE001
            pass


@dataclass(frozen=True)
class DataPaths:
    root: Path
    books: Path
    covers: Path
    cache: Path
    library_file: Path

    @classmethod
    def resolve(cls) -> "DataPaths":
        override = os.environ.get("DESLIB_DATA_DIR")
        if override:
            root = Path(override)
        elif is_frozen():
            root = app_dir()
            if not _writable(root):
                base = os.environ.get("LOCALAPPDATA") or str(Path.home())
                root = Path(base) / APP_NAME
        else:
            root = app_dir() / "userdata"

        cache = root / ".deslib"
        paths = cls(
            root=root,
            books=root / "books",
            covers=cache / "covers",
            cache=cache,
            library_file=root / "library.json",
        )
        paths.books.mkdir(parents=True, exist_ok=True)
        paths.covers.mkdir(parents=True, exist_ok=True)
        _hide(cache)
        return paths


def legacy_books_dir() -> Path:
    """Where v0.1 kept copied PDFs (``assets/books`` beside main.py)."""

    return app_dir() / "assets" / "books"
