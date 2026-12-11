"""Builds the panel data for the current or last played game."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from guide2achieve.core.panel_model import AchievementRow, build_rows
from guide2achieve.core.progress import ManualProgress, MapEntry, resolve_progress
from guide2achieve.steam.paths import game_name
from guide2achieve.steam.schema import load_schema, load_stat_defs, schema_path
from guide2achieve.steam.userstats import (
    UserStatsError, load_stat_values, load_unlocks, parse_userstats_name, userstats_path,
)


@dataclass(frozen=True)
class PanelData:
    appid: int
    game: str
    rows: list[AchievementRow]
    is_running: bool
    stats_ok: bool = True  # False when the stats file couldn't be read (e.g. mid-write): don't trust it to refresh


def pick_appid(sdir: Path, account_id: int, running) -> tuple[int, bool] | None:
    """`running`: running appids, newest first (or an int/None)."""
    if running is None:
        running = []
    elif isinstance(running, int):
        running = [running]
    for appid in running:
        if schema_path(sdir, appid).is_file():
            return appid, True
    best: tuple[int, int] | None = None
    for path in sdir.glob(f"UserGameStats_{account_id}_*.bin"):
        parsed = parse_userstats_name(path.name)
        if parsed is None or parsed[0] != account_id or not schema_path(sdir, parsed[1]).is_file():
            continue
        try:
            mtime = path.stat().st_mtime_ns
        except OSError:
            continue
        if best is None or mtime > best[1]:
            best = (parsed[1], mtime)
    return (best[0], False) if best else None


def load_panel_data(root: Path, sdir: Path, account_id: int, appid: int, is_running: bool,
                    rarity, lang: str, progress_map: dict[int, dict[str, MapEntry]] | None = None,
                    manual: ManualProgress | None = None) -> PanelData:
    defs = load_schema(schema_path(sdir, appid), appid)
    stats_file = userstats_path(sdir, account_id, appid)
    try:
        unlocks = load_unlocks(stats_file)
        values = load_stat_values(stats_file)
        stats_ok = True
    except UserStatsError:
        unlocks, values, stats_ok = {}, {}, False
    if manual is not None:  # an unlocked achievement no longer needs the player's own count
        for d in defs:
            if (d.stat_id, d.bit) in unlocks:
                manual.clear(appid, d.api_name)
    progress = resolve_progress(defs, load_stat_defs(schema_path(sdir, appid), appid), values, unlocks,
                                (progress_map or {}).get(appid, {}), manual.for_app(appid) if manual else {},
                                descs={d.api_name: d.desc(lang) for d in defs})
    try:
        percentages = rarity.percentages(appid)
    except Exception:
        percentages = {}
    return PanelData(appid, game_name(root, appid), build_rows(defs, unlocks, percentages, lang, progress), is_running,
                     stats_ok)
