"""Start with the system.

Linux: ~/.config/autostart/guide2achieve.desktop.
Windows: the "Guide2Achieve" value in HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Protocol

DESKTOP = """[Desktop Entry]\nType=Application\nName=Guide2Achieve\nComment=Trophy notifications for your Steam achievements\nExec={command}\nTerminal=false\nX-GNOME-Autostart-enabled=true\n"""

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE = "Guide2Achieve"
AUTOSTART_FLAG = "--autostart"  # tells a login start from one the user opened


class RunStore(Protocol):
    def get(self) -> str | None: ...
    def set(self, command: str) -> None: ...
    def delete(self) -> None: ...


class WinRunKey:
    """The app's value in the user's Run key (no administrator rights needed)."""

    def get(self) -> str | None:
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
                return str(winreg.QueryValueEx(key, RUN_VALUE)[0])
        except OSError:
            return None

    def set(self, command: str) -> None:
        import winreg

        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.SetValueEx(key, RUN_VALUE, 0, winreg.REG_SZ, command)

    def delete(self) -> None:
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
                winreg.DeleteValue(key, RUN_VALUE)
        except FileNotFoundError:
            pass


def _store(home: Path | None, store: RunStore | None) -> RunStore | None:
    if store is not None:
        return store
    return WinRunKey() if sys.platform == "win32" and home is None else None


def _file(home: Path | None) -> Path:
    return (home or Path.home()) / ".config" / "autostart" / "guide2achieve.desktop"


def is_autostart(home: Path | None = None, store: RunStore | None = None) -> bool:
    run = _store(home, store)
    if run is not None:
        return run.get() is not None
    return _file(home).is_file()


def set_autostart(enabled: bool, home: Path | None = None, command: str = "guide2achieve",
                  store: RunStore | None = None) -> None:
    run = _store(home, store)
    if run is not None:
        if enabled:
            run.set(command)
        else:
            run.delete()
        return
    f = _file(home)
    if enabled:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(DESKTOP.format(command=command), encoding="utf-8")
    else:
        f.unlink(missing_ok=True)


def gui_python(executable: str | None = None) -> str:
    """Windows: the pythonw.exe next to python.exe (no console window), if present."""
    exe = Path(executable or sys.executable)
    w = exe.with_name("pythonw.exe")
    return str(w) if exe.name.lower() == "python.exe" and w.is_file() else str(exe)


def launch_command(platform: str = sys.platform) -> str:
    """Command to relaunch the app: the installed script, or the current Python with -m."""
    import shutil

    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    if platform == "win32":
        # the console guide2achieve.exe would open a black window at login
        return f'"{gui_python()}" -m guide2achieve'
    return shutil.which("guide2achieve") or f"{sys.executable} -m guide2achieve"


def autostart_command(platform: str = sys.platform) -> str:
    return f"{launch_command(platform)} {AUTOSTART_FLAG}"


def is_autostart_launch(argv: list[str] | None = None) -> bool:
    return AUTOSTART_FLAG in (sys.argv if argv is None else argv)
