"""Iniciar com o sistema (Linux: ~/.config/autostart)."""

from __future__ import annotations

from pathlib import Path

DESKTOP = """[Desktop Entry]
Type=Application
Name=Guide2Achieve
Comment=Troféus estilo PlayStation para as conquistas da Steam
Exec={command}
Terminal=false
X-GNOME-Autostart-enabled=true
"""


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
    """Comando para relançar o app: o script instalado, ou o Python atual com -m."""
    import shutil
    import sys

    return shutil.which("guide2achieve") or f"{sys.executable} -m guide2achieve"
