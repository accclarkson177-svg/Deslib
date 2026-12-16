"""Visual constants: fonts, shelf materials, menu style sheet."""

from __future__ import annotations

from dataclasses import dataclass

from PyQt6.QtGui import QColor, QFont

SPINE_SERIF = ["Noto Serif SC", "Source Han Serif SC", "Noto Serif CJK SC", "Songti SC", "SimSun", "Microsoft YaHei UI"]
SPINE_LATIN = ["Palatino Linotype", "Georgia", "Cambria", "Noto Serif SC", "Times New Roman"]
UI_SANS = ["HarmonyOS Sans SC", "Microsoft YaHei UI", "PingFang SC", "Segoe UI"]


def font(families: list[str], pixel_size: float, weight: QFont.Weight = QFont.Weight.Normal) -> QFont:
    f = QFont()
    f.setFamilies(families)
    f.setPixelSize(max(1, round(pixel_size)))
    f.setWeight(weight)
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    f.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    return f


def ui_font(pixel_size: float, weight: QFont.Weight = QFont.Weight.Normal) -> QFont:
    return font(UI_SANS, pixel_size, weight)


@dataclass(frozen=True)
class ShelfMaterial:
    key: str
    label: str
    top_far: QColor        # back of the board's top face
    top_near: QColor       # front of the board's top face
    front_top: QColor      # front edge gradient
    front_bottom: QColor
    edge: QColor           # highlight where top meets front
    grain: QColor
    shadow: int            # alpha of the shadow cast under the board
    reflective: bool = False
    brackets: bool = True


MATERIALS: dict[str, ShelfMaterial] = {
    "walnut": ShelfMaterial(
        "walnut", "胡桃木",
        QColor(96, 62, 38), QColor(132, 88, 56),
        QColor(104, 66, 40), QColor(62, 37, 22),
        QColor(255, 222, 184, 95), QColor(38, 20, 8, 70), 120,
    ),
    "oak": ShelfMaterial(
        "oak", "白橡木",
        QColor(196, 162, 118), QColor(226, 198, 156),
        QColor(206, 172, 128), QColor(160, 124, 84),
        QColor(255, 246, 228, 150), QColor(120, 82, 44, 55), 95,
    ),
    "glass": ShelfMaterial(
        "glass", "玻璃",
        QColor(210, 228, 236, 40), QColor(235, 245, 250, 95),
        QColor(220, 236, 244, 70), QColor(160, 190, 205, 30),
        QColor(255, 255, 255, 220), QColor(0, 0, 0, 0), 60,
        reflective=True, brackets=False,
    ),
}

STATUS_COLORS = {
    "to_read": QColor(150, 160, 175),
    "reading": QColor(214, 84, 76),
    "done": QColor(112, 176, 120),
}
RIBBON = QColor(186, 44, 52)

MENU_QSS = """
QMenu {
    background: rgba(30, 28, 27, 246);
    color: rgba(240, 234, 224, 240);
    border: 1px solid rgba(255, 255, 255, 28);
    border-radius: 10px;
    padding: 6px;
}
QMenu::item {
    padding: 7px 26px 7px 14px;
    border-radius: 6px;
    background: transparent;
}
QMenu::item:selected { background: rgba(255, 255, 255, 26); }
QMenu::item:disabled { color: rgba(240, 234, 224, 90); }
QMenu::separator { height: 1px; background: rgba(255, 255, 255, 22); margin: 5px 8px; }
QMenu::indicator { width: 14px; height: 14px; left: 6px; }
QMenu::right-arrow { width: 8px; height: 8px; }
"""

DIALOG_QSS = """
QInputDialog, QMessageBox { background: #2a2826; }
QLabel { color: #efe8dc; font-size: 13px; }
QLineEdit, QSpinBox {
    background: #1e1d1c; color: #f4eee4; border: 1px solid #4a4642;
    border-radius: 6px; padding: 5px 8px; selection-background-color: #8a5a36;
}
QPushButton {
    background: #3a3633; color: #efe8dc; border: 1px solid #4f4a45;
    border-radius: 6px; padding: 5px 16px; min-width: 64px;
}
QPushButton:hover { background: #4a4541; }
QPushButton:default { background: #8a5a36; border-color: #a8724a; }
"""
