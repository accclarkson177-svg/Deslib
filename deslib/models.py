"""Plain data objects shared by the core and the UI."""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field, fields


class Status:
    TO_READ = "to_read"
    READING = "reading"
    DONE = "done"

    ALL = (TO_READ, READING, DONE)
    LABELS = {TO_READ: "待读", READING: "在读", DONE: "读完"}


@dataclass
class Book:
    id: str                      # content hash, stable across renames
    file_name: str               # file inside the data/books folder
    title: str
    author: str = ""
    pages: int = 0
    page_ratio: float = 1.414    # height / width of the cover page
    color: str = "#3b4a6b"       # spine cloth colour
    cover_file: str = ""         # file inside the data/covers folder
    cover_page: int = 0
    toc: list = field(default_factory=list)   # [[level, title, page], ...]
    status: str = Status.TO_READ
    added_at: float = field(default_factory=time.time)
    last_opened: float = 0.0
    order: int = 0

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Book":
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known})

    @property
    def status_label(self) -> str:
        return Status.LABELS.get(self.status, "待读")
