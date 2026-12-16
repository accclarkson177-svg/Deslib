"""Small persisted user preferences, stored inside ``library.json``."""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields


@dataclass
class Settings:
    window_x: int | None = None
    window_y: int | None = None     # bottom edge of the window
    shelf_width: int = 0            # 0 = automatic
    theme: str = "walnut"           # walnut | oak | glass
    stay_on_bottom: bool = True
    locked: bool = False
    legacy_migrated: bool = False
    last_update_check: float = 0.0
    skipped_version: str = ""

    @classmethod
    def from_dict(cls, data: dict | None) -> "Settings":
        if not isinstance(data, dict):
            return cls()
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known})

    def to_dict(self) -> dict:
        return asdict(self)
