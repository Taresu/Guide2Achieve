"""Leitura de UserGameStats_{accountId}_{appid}.bin: estado das conquistas do jogador."""

from __future__ import annotations

import re
from pathlib import Path

import vdf

Unlocks = dict[tuple[int, int], int]

_NAME = re.compile(r"^UserGameStats_(\d+)_(\d+)\.bin$")


class UserStatsError(Exception):
    """Arquivo ausente, incompleto ou ilegível."""


def parse_userstats_name(name: str) -> tuple[int, int] | None:
    m = _NAME.match(name)
    return (int(m.group(1)), int(m.group(2))) if m else None


def userstats_path(stats_dir: Path, account_id: int, appid: int) -> Path:
    return stats_dir / f"UserGameStats_{account_id}_{appid}.bin"


def load_unlocks(path: Path) -> Unlocks:
    try:
        data = vdf.binary_loads(path.read_bytes())
        cache = data["cache"]
    except Exception as exc:  # leitura no meio da escrita, arquivo truncado etc.
        raise UserStatsError(f"{path.name}: {exc}") from exc
    if not isinstance(cache, dict):
        raise UserStatsError(f"{path.name}: sem bloco cache")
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
            raise UserStatsError(f"{path.name}: AchievementTimes inválido ({exc})") from exc
    return unlocks
