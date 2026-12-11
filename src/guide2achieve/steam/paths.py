"""Finds the Steam installation and its files (read-only)."""

from __future__ import annotations

import os
import sys
from collections.abc import Mapping
from pathlib import Path

from guide2achieve.steam.registry import Reader, steam_value

_CANDIDATES = (
    ".steam/steam",
    ".local/share/Steam",
    ".var/app/com.valvesoftware.Steam/.local/share/Steam",
)


def windows_candidates(reader: Reader | None = None, env: Mapping[str, str] = os.environ) -> list[Path]:
    """Windows: the path Steam itself writes to the registry, then the default install folder."""
    found = []
    steam_path = steam_value("SteamPath", reader)
    if steam_path:
        found.append(Path(str(steam_path)))
    for var in ("ProgramFiles(x86)", "ProgramFiles"):
        if env.get(var):
            found.append(Path(env[var]) / "Steam")
    return found


def find_steam_root(home: Path | None = None, extra: list[Path] | None = None) -> Path | None:
    home = home or Path.home()
    if extra is None:
        extra = windows_candidates() if sys.platform == "win32" else []
    for candidate in [*extra, *(home / rel for rel in _CANDIDATES)]:
        try:
            root = candidate.resolve()
        except OSError:
            continue
        if (root / "appcache" / "stats").is_dir():
            return root
    return None


def stats_dir(root: Path) -> Path:
    return root / "appcache" / "stats"


def _library_roots(root: Path) -> list[Path]:
    import vdf

    roots = [root]
    try:
        data = vdf.load((root / "steamapps" / "libraryfolders.vdf").open(encoding="utf-8"))
        folders = next(iter(data.values()), {})
        for entry in folders.values():
            if isinstance(entry, dict) and entry.get("path"):
                roots.append(Path(entry["path"]))
    except Exception:
        pass
    return roots


def game_name(root: Path, appid: int) -> str:
    import vdf

    for lib in _library_roots(root):
        manifest = lib / "steamapps" / f"appmanifest_{appid}.acf"
        try:
            state = vdf.load(manifest.open(encoding="utf-8"))
            name = next(iter(state.values()), {}).get("name")
            if name:
                return str(name)
        except Exception:
            continue
    return f"App {appid}"
