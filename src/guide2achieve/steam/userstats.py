"""Reads UserGameStats_{accountId}_{appid}.bin: the player's achievement state."""

from __future__ import annotations

import re
from pathlib import Path

import vdf

Unlocks = dict[tuple[int, int], int]

_NAME = re.compile(r"^UserGameStats_(\d+)_(\d+)\.bin$")


class UserStatsError(Exception):
    """Missing, incomplete or unreadable file."""


def parse_userstats_name(name: str) -> tuple[int, int] | None:
    m = _NAME.match(name)
    return (int(m.group(1)), int(m.group(2))) if m else None


def userstats_path(stats_dir: Path, account_id: int, appid: int) -> Path:
    return stats_dir / f"UserGameStats_{account_id}_{appid}.bin"


def _read_cache(path: Path) -> dict:
    try:
        data = vdf.binary_loads(path.read_bytes())
        cache = data["cache"]
    except Exception as exc:  # read mid-write, truncated file, etc.
        raise UserStatsError(f"{path.name}: {exc}") from exc
    if not isinstance(cache, dict):
        raise UserStatsError(f"{path.name}: no cache block")
    return cache


def load_stat_values(path: Path) -> dict[int, float]:
    """Each stat's current value by stat id; a stat the game never wrote is absent (use its default)."""
    values: dict[int, float] = {}
    for key, block in _read_cache(path).items():
        if not str(key).isdigit() or not isinstance(block, dict):
            continue
        try:
            values[int(key)] = float(block["data"])
        except (KeyError, TypeError, ValueError):
            continue
    return values


def load_unlocks(path: Path) -> Unlocks:
    cache = _read_cache(path)
    unlocks: Unlocks = {}
    for key, block in cache.items():
        if not str(key).isdigit() or not isinstance(block, dict) or "data" not in block:
            continue
        try:
            bits = int(block["data"]) & 0xFFFFFFFF
        except (TypeError, ValueError):
            continue
        times = block.get("AchievementTimes") or {}
        stat = int(key)
        try:
            for bit in range(32):
                if bits >> bit & 1:
                    unlocks[(stat, bit)] = int(times.get(str(bit), 0) or 0)
        except (AttributeError, TypeError, ValueError) as exc:
            raise UserStatsError(f"{path.name}: invalid AchievementTimes ({exc})") from exc
    return unlocks
