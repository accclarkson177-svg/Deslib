"""Generate assets/icon.ico (multi-size, PNG-compressed) and assets/icon.png."""

import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PyQt6.QtCore import QBuffer, QByteArray, QIODevice
from PyQt6.QtGui import QGuiApplication

app = QGuiApplication(sys.argv)
from deslib.ui.icon import paint_icon  # noqa: E402

SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)


def png_bytes(size: int) -> bytes:
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    paint_icon(size).save(buffer, "PNG")
    return bytes(data)


def main() -> None:
    assets = ROOT / "assets"
    assets.mkdir(exist_ok=True)
    images = [(size, png_bytes(size)) for size in SIZES]
    header = struct.pack("<HHH", 0, 1, len(images))
    offset = 6 + 16 * len(images)
    entries, blobs = b"", b""
    for size, blob in images:
        dim = 0 if size >= 256 else size
        entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(blob), offset)
        offset += len(blob)
        blobs += blob
    (assets / "icon.ico").write_bytes(header + entries + blobs)
    paint_icon(512).save(str(assets / "icon.png"))
    print("wrote", assets / "icon.ico")


if __name__ == "__main__":
    main()
