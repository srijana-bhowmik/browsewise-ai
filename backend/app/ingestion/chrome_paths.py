"""Locate Chrome profiles on Windows, macOS and Linux."""
import os
import platform
from pathlib import Path


def chrome_user_data_dirs(system: str | None = None, home: Path | None = None) -> list[Path]:
    system, home = system or platform.system(), home or Path.home()
    if system == "Windows":
        local = Path(os.environ.get("LOCALAPPDATA") or home / "AppData" / "Local")
        return [local / "Google" / "Chrome" / "User Data"]
    if system == "Darwin":
        return [home / "Library" / "Application Support" / "Google" / "Chrome"]
    return [home / ".config" / "google-chrome", home / ".config" / "chromium"]


def find_history_files(roots: list[Path] | None = None) -> list[dict]:
    found = []
    for root in roots if roots is not None else chrome_user_data_dirs():
        for path in sorted(root.glob("*/History")):
            if path.parent.name == "Default" or path.parent.name.startswith("Profile "):
                found.append({"profile": path.parent.name, "path": str(path)})
    return found
