"""Lightweight background update checker backed by GitHub Releases API."""

from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from PyQt6.QtCore import QObject, QThread, QTimer, pyqtSignal

from . import APP_NAME, __version__

DEFAULT_RELEASE_API = "https://api.github.com/repos/accclarkson177-svg/Deslib/releases/latest"
WEBSITE_URL = "https://acxikaly.top/Deslib/"
RELEASES_PAGE_URL = "https://github.com/accclarkson177-svg/Deslib/releases/latest"
AUTO_CHECK_COOLDOWN = 2 * 3600       # at most once every 2h across restarts
PERIODIC_INTERVAL_MS = 6 * 3600_000  # re-check every 6h for long-running desktop widgets


def parse_version(tag: str) -> tuple[int, ...]:
    """Convert ``'v0.2.1'`` or ``'0.2.1'`` into ``(0, 2, 1)``."""

    cleaned = tag.strip().lstrip("vV").split("-", 1)[0]
    parts = [int(m) for m in re.findall(r"\d+", cleaned)]
    return tuple(parts) if parts else (0,)


def is_newer(remote_tag: str, local_version: str = __version__) -> bool:
    return parse_version(remote_tag) > parse_version(local_version)


@dataclass(frozen=True)
class UpdateInfo:
    version: str
    tag_name: str
    html_url: str
    download_url: str
    notes: str = ""


def fetch_latest_release(api_url: str | None = None, timeout: float = 6.0) -> UpdateInfo:
    url = api_url or os.environ.get("DESLIB_UPDATE_URL") or DEFAULT_RELEASE_API
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"{APP_NAME}/{__version__}",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8", errors="replace"))

    tag = str(payload.get("tag_name") or "").strip()
    if not tag:
        raise ValueError("未读取到版本号")
    version = tag.lstrip("vV")
    html_url = str(payload.get("html_url") or RELEASES_PAGE_URL)
    notes = str(payload.get("body") or "").strip()

    download_url = ""
    for asset in payload.get("assets") or []:
        name = str(asset.get("name") or "").lower()
        browser_url = str(asset.get("browser_download_url") or "")
        if name.endswith(".zip") and browser_url:
            download_url = browser_url
            if "windows" in name:
                break
    if not download_url:
        download_url = html_url

    return UpdateInfo(
        version=version,
        tag_name=tag,
        html_url=html_url,
        download_url=download_url,
        notes=notes,
    )


class _FetchThread(QThread):
    succeeded = pyqtSignal(object, bool)
    failed = pyqtSignal(str, bool)

    def __init__(self, manual: bool, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.manual = manual

    def run(self) -> None:
        try:
            info = fetch_latest_release()
            self.succeeded.emit(info, self.manual)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            self.failed.emit(str(exc), self.manual)


class UpdateChecker(QObject):
    """Non-blocking release checker emitting Qt signals onto the UI thread."""

    updateAvailable = pyqtSignal(object, bool)   # (UpdateInfo, manual_trigger)
    upToDate = pyqtSignal(str)                   # current version (manual only)
    checkFailed = pyqtSignal(str)                # error summary (manual only)

    def __init__(self, settings, save_settings, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self._save_settings = save_settings
        self._thread: _FetchThread | None = None
        self.latest_info: UpdateInfo | None = None

        self._periodic = QTimer(self)
        self._periodic.setInterval(PERIODIC_INTERVAL_MS)
        self._periodic.timeout.connect(lambda: self.check(manual=False))

    def start_background_schedule(self, initial_delay_ms: int = 3500) -> None:
        QTimer.singleShot(initial_delay_ms, lambda: self.check(manual=False))
        self._periodic.start()

    def check(self, manual: bool = False) -> None:
        if self._thread is not None and self._thread.isRunning():
            return
        now = time.time()
        forced_url = os.environ.get("DESLIB_UPDATE_URL")
        if not manual and not forced_url:
            if now - float(self._settings.last_update_check or 0.0) < AUTO_CHECK_COOLDOWN:
                return

        thread = _FetchThread(manual, self)
        thread.succeeded.connect(self._on_succeeded)
        thread.failed.connect(self._on_failed)
        thread.finished.connect(self._on_thread_done)
        self._thread = thread
        thread.start()

    def _on_succeeded(self, info: UpdateInfo, manual: bool) -> None:
        self._settings.last_update_check = time.time()
        self._save_settings()
        if is_newer(info.tag_name, __version__):
            self.latest_info = info
            if manual or info.version != self._settings.skipped_version:
                self.updateAvailable.emit(info, manual)
        elif manual:
            self.upToDate.emit(__version__)

    def _on_failed(self, reason: str, manual: bool) -> None:
        if manual:
            self.checkFailed.emit(reason)

    def wait(self, timeout_ms: int = 1500) -> None:
        self._periodic.stop()
        if self._thread is not None and self._thread.isRunning():
            self._thread.wait(timeout_ms)

    def _on_thread_done(self) -> None:
        if self._thread is not None:
            self._thread.deleteLater()
            self._thread = None
