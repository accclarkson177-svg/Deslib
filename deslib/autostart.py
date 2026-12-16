"""Windows "run at login" via the per-user Run registry key."""

from __future__ import annotations

import sys
from pathlib import Path

from .paths import app_dir, is_frozen

_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_VALUE = "Deslib"

try:
    import winreg
except ImportError:  # not Windows
    winreg = None


def supported() -> bool:
    return winreg is not None


def command() -> str:
    if is_frozen():
        return f'"{Path(sys.executable).resolve()}"'
    exe = Path(sys.executable).resolve()
    pythonw = exe.with_name("pythonw.exe")
    if pythonw.is_file():
        exe = pythonw
    return f'"{exe}" "{app_dir() / "main.py"}"'


def is_enabled() -> bool:
    if winreg is None:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_READ) as key:
            value, _ = winreg.QueryValueEx(key, _VALUE)
        return bool(value)
    except OSError:
        return False


def set_enabled(enable: bool) -> None:
    if winreg is None:
        return
    if enable:
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, _VALUE, 0, winreg.REG_SZ, command())
    else:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
                winreg.DeleteValue(key, _VALUE)
        except FileNotFoundError:
            pass
