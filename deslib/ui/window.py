"""Top-level frameless desktop window hosting the shelf."""

from __future__ import annotations

import os
import subprocess
import sys

from PyQt6.QtCore import QPoint, QRect, QSize, Qt, QTimer, QUrl
from PyQt6.QtGui import QAction, QActionGroup, QCloseEvent, QDesktopServices, QFont
from PyQt6.QtWidgets import QApplication, QFileDialog, QInputDialog, QMenu, QVBoxLayout, QWidget

from .. import APP_DISPLAY_NAME, __version__, autostart
from ..importer import ImportManager
from ..library import Library
from ..models import Book, Status
from ..settings import Settings
from ..updater import WEBSITE_URL, UpdateChecker, UpdateInfo
from .info_card import InfoCard
from .shelf import ShelfView
from .theme import DIALOG_QSS, MATERIALS, MENU_QSS, ui_font
from .toast import Toast


def styled_menu(parent: QWidget | None = None, title: str = "") -> QMenu:
    menu = QMenu(title, parent)
    menu.setWindowFlags(menu.windowFlags() | Qt.WindowType.FramelessWindowHint
                        | Qt.WindowType.NoDropShadowWindowHint)
    menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    menu.setStyleSheet(MENU_QSS)
    menu.setFont(ui_font(13))
    return menu


class LibraryWindow(QWidget):
    def __init__(self, library: Library, importer: ImportManager, settings: Settings,
                 save_settings, updater: UpdateChecker | None = None) -> None:
        super().__init__()
        self.library = library
        self.importer = importer
        self.settings = settings
        self._save_settings = save_settings
        self.updater = updater
        self._latest_update: UpdateInfo | None = None
        self._pending_removals: list[Book] = []

        self.setWindowTitle(APP_DISPLAY_NAME)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self._apply_window_flags()

        self.shelf = ShelfView(library.cover_path, self)
        self.shelf.set_material(settings.theme)
        self.shelf.fixed_width = settings.shelf_width
        self.shelf.locked = settings.locked
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.shelf)

        self.card = InfoCard()
        self.toast = Toast()

        # wiring ---------------------------------------------------------------
        self.shelf.sizeChanged.connect(self._fit_to_shelf)
        self.shelf.openRequested.connect(self.open_book)
        self.shelf.contextRequested.connect(self._show_menu)
        self.shelf.filesDropped.connect(self.importer.import_files)
        self.shelf.orderChanged.connect(self.library.reorder)
        self.shelf.shelfWidthChanged.connect(self._on_shelf_width)
        self.shelf.windowMoved.connect(self._remember_position)
        self.shelf.hoverChanged.connect(self._on_hover)
        self.shelf.updateBadgeClicked.connect(self._open_update_page)

        self.library.changed.connect(lambda: self.shelf.sync(self.library.books()))
        self.library.bookUpdated.connect(self._on_book_updated)
        self.importer.started.connect(self.shelf.add_ghost)
        self.importer.finished.connect(self._on_import_finished)
        self.importer.failed.connect(self._on_import_failed)
        self.importer.duplicate.connect(self._on_duplicate)

        if self.updater is not None:
            self.updater.updateAvailable.connect(self._on_update_available)
            self.updater.upToDate.connect(self._on_up_to_date)
            self.updater.checkFailed.connect(self._on_update_failed)

        self.shelf.sync(self.library.books(), animate_new=False)
        self._fit_to_shelf(self.shelf.sizeHint(), initial=True)

    # =============================================================== window
    def _apply_window_flags(self) -> None:
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if self.settings.stay_on_bottom:
            flags |= Qt.WindowType.WindowStaysOnBottomHint
        visible = self.isVisible()
        self.setWindowFlags(flags)
        if visible:
            self.show()

    def _fit_to_shelf(self, size: QSize, initial: bool = False) -> None:
        """Resize to the shelf, keeping the bottom-left corner where it was."""

        old = self.geometry()
        self.setFixedSize(size)
        if initial:
            self.move(self._initial_position(size))
        else:
            self.move(old.left(), old.bottom() - size.height() + 1)

    def _initial_position(self, size: QSize) -> QPoint:
        x, bottom = self.settings.window_x, self.settings.window_y
        if x is not None and bottom is not None:
            target = QRect(x, bottom - size.height(), size.width(), size.height())
            for screen in QApplication.screens():
                if screen.availableGeometry().intersects(target):
                    return target.topLeft()
        screen = QApplication.primaryScreen().availableGeometry()
        visible_w = round(self.shelf._board_left() + self.shelf._board_width() + 12)
        return QPoint(screen.center().x() - visible_w // 2, screen.bottom() - size.height() - 90)

    def _remember_position(self) -> None:
        geo = self.geometry()
        self.settings.window_x = geo.left()
        self.settings.window_y = geo.bottom() + 1
        self._save_settings()

    def _on_shelf_width(self, width: int) -> None:
        self.settings.shelf_width = width
        self._save_settings()

    def anchor_rect(self) -> QRect:
        board_w = round(self.shelf._board_left() + self.shelf._board_width())
        return QRect(self.mapToGlobal(QPoint(0, 0)), QSize(max(120, board_w), self.height()))

    def bring_to_front(self) -> None:
        self.show()
        self.raise_()

    # ================================================================ books
    def open_book(self, book_id: str) -> None:
        book = self.library.get(book_id)
        if book is None:
            return
        path = self.library.pdf_path(book)
        if not path.is_file():
            self.toast.show_message("找不到这本书的文件", self.anchor_rect(), "error")
            return
        try:
            if sys.platform == "win32":
                os.startfile(str(path))
            else:
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
        except OSError as error:
            self.toast.show_message(f"无法打开：{error}", self.anchor_rect(), "error")
            return
        self.card.dismiss()
        self.library.mark_opened(book_id)

    def reveal_book(self, book: Book) -> None:
        path = self.library.pdf_path(book)
        if sys.platform == "win32":
            subprocess.Popen(["explorer", "/select,", str(path)])
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.parent)))

    def rename_book(self, book: Book) -> None:
        self.card.dismiss()
        dialog = QInputDialog(self)
        dialog.setWindowTitle("重命名")
        dialog.setLabelText("书脊上显示的名字：")
        dialog.setTextValue(book.title)
        dialog.setStyleSheet(DIALOG_QSS)
        dialog.setFont(ui_font(13))
        dialog.resize(360, 120)
        if dialog.exec():
            title = dialog.textValue().strip()
            if title:
                self.library.update(book.id, title=title)

    def choose_cover_page(self, book: Book) -> None:
        self.card.dismiss()
        dialog = QInputDialog(self)
        dialog.setWindowTitle("指定封面页")
        dialog.setLabelText(f"用第几页作为封面？（1 – {max(1, book.pages)}）")
        dialog.setInputMode(QInputDialog.InputMode.IntInput)
        dialog.setIntRange(1, max(1, book.pages))
        dialog.setIntValue(book.cover_page + 1)
        dialog.setStyleSheet(DIALOG_QSS)
        dialog.setFont(ui_font(13))
        if dialog.exec():
            self.importer.change_cover(book, dialog.intValue() - 1)

    def remove_book(self, book: Book) -> None:
        self.card.dismiss()
        removed = self.library.remove(book.id)
        if removed is None:
            return
        self._pending_removals.append(removed)

        def undo() -> None:
            if removed in self._pending_removals:
                self._pending_removals.remove(removed)
                self.library.restore(removed)

        def finalize() -> None:
            if removed in self._pending_removals:
                self._pending_removals.remove(removed)
                self.library.purge_files(removed)

        self.toast.show_message(f"已移出《{_short(book.title)}》", self.anchor_rect(), "warn",
                                action_text="撤销", action=undo, on_expire=finalize, duration=5000)

    def flush_pending(self) -> None:
        self.toast.flush()
        for book in list(self._pending_removals):
            self.library.purge_files(book)
        self._pending_removals.clear()

    def sort_books(self, mode: str) -> None:
        books = self.library.books()
        status_rank = {Status.READING: 0, Status.TO_READ: 1, Status.DONE: 2}
        if mode == "title":
            books.sort(key=lambda b: b.title.casefold())
        elif mode == "status":
            books.sort(key=lambda b: (status_rank.get(b.status, 1), b.order))
        elif mode == "added":
            books.sort(key=lambda b: b.added_at)
        elif mode == "pages":
            books.sort(key=lambda b: b.pages)
        elif mode == "color":
            from PyQt6.QtGui import QColor
            books.sort(key=lambda b: (QColor(b.color).hslHueF() + 1) % 2)
        self.library.reorder([b.id for b in books])

    def add_files_dialog(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(self, "添加 PDF 到书架", "", "PDF 文件 (*.pdf)")
        if files:
            self.importer.import_files(files)

    # ============================================================ callbacks
    def _on_hover(self, book_id: str, rect: QRect) -> None:
        if not book_id:
            self.card.dismiss()
            return
        book = self.library.get(book_id)
        if book is not None:
            self.card.present(book, rect)

    def _on_book_updated(self, book_id: str) -> None:
        book = self.library.get(book_id)
        if book is not None:
            self.shelf.book_updated(book)

    def _on_import_finished(self, token: str, book: Book) -> None:
        self.shelf.remove_ghost(token)
        self.toast.show_message(f"《{_short(book.title)}》已上架", self.anchor_rect())

    def _on_import_failed(self, token: str, title: str, message: str) -> None:
        self.shelf.remove_ghost(token)
        self.toast.show_message(f"《{_short(title)}》导入失败：{message[:40]}", self.anchor_rect(), "error", duration=5000)

    def _on_duplicate(self, token: str, book_id: str) -> None:
        self.shelf.remove_ghost(token)
        book = self.library.get(book_id)
        name = _short(book.title) if book else "这本书"
        self.toast.show_message(f"《{name}》已经在书架上了", self.anchor_rect(), "warn")

    def _on_update_available(self, info: UpdateInfo, _manual: bool) -> None:
        self._latest_update = info
        self.shelf.set_update_version(info.version)
        self.toast.show_message(
            f"发现新版本 v{info.version}",
            self.anchor_rect(),
            "info",
            action_text="前往更新",
            action=self._open_update_page,
            duration=10000,
        )

    def _on_up_to_date(self, current: str) -> None:
        self.toast.show_message(f"当前已是最新版本 v{current}", self.anchor_rect(), "info")

    def _on_update_failed(self, _reason: str) -> None:
        self.toast.show_message("暂时无法连接更新服务，请稍后再试", self.anchor_rect(), "warn")

    def _open_update_page(self) -> None:
        url = WEBSITE_URL
        if self._latest_update is not None and self._latest_update.html_url:
            url = self._latest_update.html_url
        QDesktopServices.openUrl(QUrl(url))

    def _skip_update(self, version: str) -> None:
        self.settings.skipped_version = version
        self.shelf.set_update_version("")
        self._save_settings()

    # ================================================================ menus
    def _show_menu(self, book_id: str, global_pos: QPoint) -> None:
        self.card.dismiss()
        book = self.library.get(book_id) if book_id else None
        menu = styled_menu(self)
        if book is not None:
            self._fill_book_menu(menu, book)
            menu.addSeparator()
            shelf_menu = styled_menu(menu, "书架")
            self._fill_shelf_menu(shelf_menu)
            menu.addMenu(shelf_menu)
        else:
            self._fill_shelf_menu(menu)
        menu.exec(global_pos)

    def _fill_book_menu(self, menu: QMenu, book: Book) -> None:
        open_action = menu.addAction("打开")
        bold = open_action.font()
        bold.setWeight(QFont.Weight.Bold)
        open_action.setFont(bold)
        open_action.triggered.connect(lambda: self.open_book(book.id))

        status_menu = styled_menu(menu, f"状态：{book.status_label}")
        group = QActionGroup(status_menu)
        for status in Status.ALL:
            action = status_menu.addAction(Status.LABELS[status])
            action.setCheckable(True)
            action.setChecked(book.status == status)
            group.addAction(action)
            action.triggered.connect(lambda _=False, s=status: self.library.update(book.id, status=s))
        menu.addMenu(status_menu)

        menu.addAction("重命名…").triggered.connect(lambda: self.rename_book(book))

        cover_menu = styled_menu(menu, "封面")
        if book.pages > 1:
            nxt = cover_menu.addAction("换成下一页")
            nxt.setEnabled(book.cover_page + 1 < book.pages)
            nxt.triggered.connect(lambda: self.importer.change_cover(book, book.cover_page + 1))
            prev = cover_menu.addAction("换成上一页")
            prev.setEnabled(book.cover_page > 0)
            prev.triggered.connect(lambda: self.importer.change_cover(book, book.cover_page - 1))
        cover_menu.addAction("指定页码…").triggered.connect(lambda: self.choose_cover_page(book))
        menu.addMenu(cover_menu)

        menu.addAction("在资源管理器中显示").triggered.connect(lambda: self.reveal_book(book))
        menu.addSeparator()
        menu.addAction("移出书架").triggered.connect(lambda: self.remove_book(book))

    def _fill_shelf_menu(self, menu: QMenu) -> None:
        if self._latest_update is not None:
            upd_menu = styled_menu(menu, f"✦ 发现新版本 v{self._latest_update.version}")
            upd_menu.addAction("查看更新说明与下载 (GitHub Release)").triggered.connect(
                lambda: QDesktopServices.openUrl(QUrl(self._latest_update.html_url))
            )
            upd_menu.addAction("直接下载新版压缩包 (.zip)").triggered.connect(
                lambda: QDesktopServices.openUrl(QUrl(self._latest_update.download_url))
            )
            upd_menu.addAction("打开 Deslib 宣传官网").triggered.connect(
                lambda: QDesktopServices.openUrl(QUrl(WEBSITE_URL))
            )
            upd_menu.addSeparator()
            upd_menu.addAction(f"忽略 v{self._latest_update.version} 提醒").triggered.connect(
                lambda: self._skip_update(self._latest_update.version)
            )
            menu.addMenu(upd_menu)
            menu.addSeparator()

        menu.addAction("添加 PDF…").triggered.connect(self.add_files_dialog)

        sort_menu = styled_menu(menu, "整理书架")
        for label, mode in (("按书名", "title"), ("在读优先", "status"), ("按加入时间", "added"),
                            ("按厚度", "pages"), ("按颜色", "color")):
            sort_menu.addAction(label).triggered.connect(lambda _=False, m=mode: self.sort_books(m))
        sort_menu.setEnabled(len(self.library) > 1)
        menu.addMenu(sort_menu)

        material_menu = styled_menu(menu, "书架材质")
        group = QActionGroup(material_menu)
        for key, material in MATERIALS.items():
            action = material_menu.addAction(material.label)
            action.setCheckable(True)
            action.setChecked(self.settings.theme == key)
            group.addAction(action)
            action.triggered.connect(lambda _=False, k=key: self._set_material(k))
        menu.addMenu(material_menu)

        auto_width = menu.addAction("自动宽度")
        auto_width.setCheckable(True)
        auto_width.setChecked(self.settings.shelf_width == 0)
        auto_width.setToolTip("也可以拖动书架右端调整宽度")
        auto_width.triggered.connect(self._reset_width)

        menu.addSeparator()
        lock = menu.addAction("锁定位置")
        lock.setCheckable(True)
        lock.setChecked(self.settings.locked)
        lock.triggered.connect(self._toggle_lock)

        bottom = menu.addAction("固定在桌面底层")
        bottom.setCheckable(True)
        bottom.setChecked(self.settings.stay_on_bottom)
        bottom.triggered.connect(self._toggle_bottom)

        if autostart.supported():
            auto = menu.addAction("开机自动启动")
            auto.setCheckable(True)
            auto.setChecked(autostart.is_enabled())
            auto.triggered.connect(lambda checked: self._set_autostart(checked))

        menu.addAction("打开书库文件夹").triggered.connect(
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.library.paths.root))))
        if self.updater is not None:
            menu.addAction(f"检查更新（当前 v{__version__}）").triggered.connect(
                lambda: self.updater.check(manual=True)
            )
        menu.addSeparator()
        menu.addAction("退出").triggered.connect(QApplication.instance().quit)

    # ------------------------------------------------------------- settings
    def _set_material(self, key: str) -> None:
        self.settings.theme = key
        self.shelf.set_material(key)
        self._save_settings()

    def _reset_width(self) -> None:
        self.settings.shelf_width = 0
        self.shelf.fixed_width = 0
        self.shelf.relayout()
        self._save_settings()

    def _toggle_lock(self, checked: bool) -> None:
        self.settings.locked = checked
        self.shelf.locked = checked
        self._save_settings()

    def _toggle_bottom(self, checked: bool) -> None:
        self.settings.stay_on_bottom = checked
        self._apply_window_flags()
        self._save_settings()

    def _set_autostart(self, enabled: bool) -> None:
        try:
            autostart.set_enabled(enabled)
            self.toast.show_message("已开启开机启动" if enabled else "已关闭开机启动", self.anchor_rect())
        except OSError as error:
            self.toast.show_message(f"设置失败：{error}", self.anchor_rect(), "error")

    def closeEvent(self, event: QCloseEvent) -> None:
        self.card.dismiss()
        self.toast.hide()
        super().closeEvent(event)


def _short(title: str, limit: int = 14) -> str:
    return title if len(title) <= limit else title[: limit - 1] + "…"
