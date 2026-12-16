"""PDF inspection with PyMuPDF (imported lazily: heavy native module)."""

from __future__ import annotations

import colorsys
import re
from pathlib import Path

from .colors import dominant_color, spine_color

COVER_HEIGHT_PX = 960
JUNK_AUTHORS = {"administrator", "admin", "user", "unknown", "author", "owner", "microsoft"}
FRONT_MATTER = {"目录", "目 录", "封面", "版权", "版权页", "扉页", "书名页", "contents", "table of contents",
                "cover", "copyright", "title page", "title"}


def _plausible_author(author: str) -> bool:
    if not author or len(author) > 40 or author.casefold() in JUNK_AUTHORS:
        return False
    # a single lowercase ASCII word is almost always a user/account name
    if author.isascii() and author.islower() and " " not in author:
        return False
    return True


def clean_title(stem: str) -> str:
    title = re.sub(r"[\(\[（【][^)\]）】]*(z-lib|zlib|libgen|epub|pdf|ebook)[^)\]）】]*[\)\]）】]", "", stem, flags=re.I)
    title = re.sub(r"\s*\(\d+\)$", "", title)
    title = title.replace("_", " ")
    if " " not in title:
        title = title.replace("-", " ")
    title = re.sub(r"\s+", " ", title).strip()
    return title or stem


def _ink_ratio(page) -> float:
    """Share of 'non-paper' pixels in a tiny render of ``page``."""

    import pymupdf

    zoom = 48 / max(page.rect.width, 1)
    pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False, colorspace=pymupdf.csRGB)
    data = pix.samples
    n = pix.n
    inked = 0
    total = 0
    for i in range(0, len(data) - n + 1, n):
        total += 1
        h, s, v = colorsys.rgb_to_hsv(data[i] / 255, data[i + 1] / 255, data[i + 2] / 255)
        if v < 0.82 or s > 0.22:
            inked += 1
    return inked / max(total, 1)


def pick_cover_page(doc) -> int:
    """The first page that looks like a real, printed cover."""

    for index in range(min(3, doc.page_count)):
        if _ink_ratio(doc.load_page(index)) >= 0.15:
            return index
    return 0


def render_cover(doc, page_index: int, out_path_stem: Path) -> tuple[Path, float, str]:
    """Render ``page_index`` and return (cover file, height/width ratio, colour)."""

    import pymupdf

    page = doc.load_page(page_index)
    rect = page.rect
    ratio = rect.height / max(rect.width, 1)
    zoom = min(4.0, max(1.0, COVER_HEIGHT_PX / max(rect.height, 1)))
    pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False, colorspace=pymupdf.csRGB)

    out_path = out_path_stem.with_suffix(".jpg")
    try:
        pix.save(str(out_path), jpg_quality=88)
    except Exception:  # very old PyMuPDF without JPEG output
        out_path = out_path_stem.with_suffix(".png")
        pix.save(str(out_path))

    thumb_zoom = 40 / max(rect.width, 1)
    thumb = page.get_pixmap(matrix=pymupdf.Matrix(thumb_zoom, thumb_zoom), alpha=False, colorspace=pymupdf.csRGB)
    rgb = dominant_color(thumb.samples, thumb.n)
    return out_path, ratio, spine_color(rgb, out_path_stem.name)


def analyze(pdf_path: Path, covers_dir: Path, book_id: str, cover_page: int | None = None) -> dict:
    """Extract everything the shelf needs from one PDF."""

    import pymupdf

    doc = pymupdf.open(str(pdf_path))
    try:
        if doc.page_count == 0:
            raise ValueError("PDF 没有页面")
        if cover_page is None:
            cover_page = pick_cover_page(doc)
        cover_page = max(0, min(cover_page, doc.page_count - 1))
        cover_file, ratio, color = render_cover(doc, cover_page, covers_dir / f"{book_id}_p{cover_page}")

        meta = doc.metadata or {}
        author = (meta.get("author") or "").strip()
        if not _plausible_author(author):
            author = ""

        toc = []
        try:
            for level, title, page in doc.get_toc(simple=True)[:80]:
                title = re.sub(r"\s+", " ", str(title)).strip()
                if title and title.casefold() not in FRONT_MATTER:
                    toc.append([int(level), title, int(page)])
            toc = toc[:60]
        except Exception:
            toc = []

        return {
            "pages": doc.page_count,
            "author": author,
            "toc": toc,
            "cover_page": cover_page,
            "cover_file": cover_file.name,
            "page_ratio": round(ratio, 4),
            "color": color,
        }
    finally:
        doc.close()
