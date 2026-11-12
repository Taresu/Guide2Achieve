"""Localiza a instalação da Steam e seus arquivos (somente leitura)."""

from __future__ import annotations

from pathlib import Path

_CANDIDATES = (
    ".steam/steam",
    ".local/share/Steam",
    ".var/app/com.valvesoftware.Steam/.local/share/Steam",
)


def find_steam_root(home: Path | None = None) -> Path | None:
    home = home or Path.home()
    for rel in _CANDIDATES:
        try:
            root = (home / rel).resolve()
        except OSError:
            continue
        if (root / "appcache" / "stats").is_dir():
            return root
    return None


def stats_dir(root: Path) -> Path:
    return root / "appcache" / "stats"
