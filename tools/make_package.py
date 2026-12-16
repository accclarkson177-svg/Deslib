"""Assemble the 3-file release folder & zip: Deslib.exe + Uninstall.exe + library.json."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from deslib import __version__  # noqa: E402
from deslib.settings import Settings  # noqa: E402


def find_csc() -> Path:
    windir = Path(os.environ.get("WINDIR", r"C:\Windows"))
    candidates = [
        windir / "Microsoft.NET" / "Framework64" / "v4.0.30319" / "csc.exe",
        windir / "Microsoft.NET" / "Framework" / "v4.0.30319" / "csc.exe",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("Could not locate built-in Windows C# compiler (csc.exe)")


def build_uninstaller(out_exe: Path, icon_path: Path) -> None:
    csc = find_csc()
    src = ROOT / "tools" / "Uninstall.cs"
    out_exe.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(csc),
        "/nologo",
        "/target:winexe",
        "/optimize+",
        f"/out:{out_exe}",
        f"/win32icon:{icon_path}",
        "/r:System.Windows.Forms.dll",
        "/r:System.Drawing.dll",
        str(src),
    ]
    subprocess.run(cmd, check=True)


def initial_library_json() -> str:
    payload = {
        "app": "Deslib",
        "version": 2,
        "app_version": __version__,
        "settings": Settings(legacy_migrated=True).to_dict(),
        "books": [],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def main() -> None:
    dist = ROOT / "dist"
    exe_src = dist / "Deslib.exe"
    if not exe_src.is_file():
        raise FileNotFoundError(f"Expected single-file executable at {exe_src}")

    icon_path = ROOT / "assets" / "icon.ico"
    stage = dist / "release"
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True)

    shutil.copy2(exe_src, stage / "Deslib.exe")
    build_uninstaller(stage / "Uninstall.exe", icon_path)
    (stage / "library.json").write_text(initial_library_json(), encoding="utf-8")

    versioned_zip = dist / f"Deslib-v{__version__}-windows-x64.zip"
    latest_zip = dist / "Deslib-windows-x64.zip"
    for target in (versioned_zip, latest_zip):
        if target.exists():
            target.unlink()

    with zipfile.ZipFile(versioned_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for name in ("Deslib.exe", "Uninstall.exe", "library.json"):
            zf.write(stage / name, arcname=name)

    shutil.copy2(versioned_zip, latest_zip)
    size_mb = versioned_zip.stat().st_size / (1024 * 1024)
    print(f"Packaged {versioned_zip.name} ({size_mb:.1f} MB) with [Deslib.exe, Uninstall.exe, library.json]")


if __name__ == "__main__":
    main()
