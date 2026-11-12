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
