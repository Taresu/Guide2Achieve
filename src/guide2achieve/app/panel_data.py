"""Monta os dados do painel para o jogo atual ou o último jogado."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from guide2achieve.core.panel_model import AchievementRow, build_rows
from guide2achieve.steam.paths import game_name
from guide2achieve.steam.schema import load_schema, schema_path
from guide2achieve.steam.userstats import (
    UserStatsError, load_unlocks, parse_userstats_name, userstats_path,
)


@dataclass(frozen=True)
class PanelData:
    appid: int
    game: str
    rows: list[AchievementRow]
    is_running: bool


def pick_appid(sdir: Path, account_id: int, running) -> tuple[int, bool] | None:
    """`running`: appids em execução, do mais novo para o mais antigo (ou um int/None)."""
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
                    rarity, lang: str) -> PanelData:
    defs = load_schema(schema_path(sdir, appid), appid)
    try:
        unlocks = load_unlocks(userstats_path(sdir, account_id, appid))
    except UserStatsError:
        unlocks = {}
    try:
        percentages = rarity.percentages(appid)
    except Exception:
        percentages = {}
    return PanelData(appid, game_name(root, appid), build_rows(defs, unlocks, percentages, lang), is_running)
