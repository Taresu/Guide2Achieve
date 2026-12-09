"""Start with the system (Linux: ~/.config/autostart)."""

from __future__ import annotations

from pathlib import Path

DESKTOP = """[Desktop Entry]\nType=Application\nName=Guide2Achieve\nComment=Trophy notifications for your Steam achievements\nExec={command}\nTerminal=false\nX-GNOME-Autostart-enabled=true\n"""


def _file(home: Path | None) -> Path:
    return (home or Path.home()) / ".config" / "autostart" / "guide2achieve.desktop"


def is_autostart(home: Path | None = None) -> bool:
    return _file(home).is_file()


def set_autostart(enabled: bool, home: Path | None = None, command: str = "guide2achieve") -> None:
    f = _file(home)
    if enabled:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(DESKTOP.format(command=command))
    else:
        f.unlink(missing_ok=True)


def launch_command() -> str:
    """Command to relaunch the app: the installed script, or the current Python with -m."""
    import shutil
    import sys

    return shutil.which("guide2achieve") or f"{sys.executable} -m guide2achieve"
