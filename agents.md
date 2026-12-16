# Agent Instructions: Deslib（桌面图书馆）

## 1. Product
A frameless, transparent PyQt6 desktop widget that turns to-read PDFs into a
realistic bookshelf. Users drop PDFs on it; each becomes a book whose **spine**
stands on a wooden (or glass) board. Hovering pulls a book out and turns it in
3-D to show the cover (record-crate browsing feel). Ships as a Windows exe.

## 2. Tech stack
- PyQt6 (custom painting; no QML), PyMuPDF (`pymupdf`, imported lazily inside `deslib/pdfmeta.py`).
- Data: `%APPDATA%\Deslib\{books,covers,library.json,settings.json}`; override with `DESLIB_DATA_DIR`;
  portable mode when a `portable` file/folder sits next to the exe.
- Packaging: PyInstaller via `Deslib.spec` / `build.ps1`.

## 3. Architecture (keep the split)
- Core (no widgets): `paths.py`, `models.py`, `settings.py`, `library.py`, `importer.py`, `pdfmeta.py`, `colors.py`, `autostart.py`.
- UI: `ui/shelf.py` is ONE custom-painted widget for all books (do not go back to one QWidget per book);
  `ui/book_art.py` paints & caches spine/cover pixmaps; `ui/window.py` owns menus and actions.
- Imports run on a `QThreadPool` (max 2); results return to the GUI thread through signals.
- Books are identified by a content hash (`Book.id`); duplicates are rejected.

## 4. Visual rules
- Spine colour = cover dominant colour (fallback cloth palette); thickness ∝ pages; height from page ratio.
- CJK titles vertical & upright, Latin runs rotated 90°; ellipsis `︙` / `…`.
- Animations are eased per frame in `ShelfView._tick`; the timer must stop when everything has settled.
- Never repaint spines every frame — use the `SpineArt` caches (key includes status / dust / DPR).
- All user-facing text in Simplified Chinese.

## 5. Coding rules
1. No blocking work on the GUI thread (PDF parsing, copying, hashing).
2. Persist with atomic writes (`tmp` + `os.replace`).
3. Removing a book is undoable for a few seconds; files are purged only afterwards.
4. Keep the app working when frozen (`paths.resource_dir()`, `sys.frozen`).
