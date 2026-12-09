"""Reads UserGameStatsSchema_{appid}.bin (binary KeyValues)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import vdf


@dataclass(frozen=True)
class AchievementDef:
    api_name: str
    stat_id: int
    bit: int
    names: dict[str, str] = field(hash=False, compare=True)
    descs: dict[str, str] = field(hash=False, compare=True)
    hidden: bool
    icon: str
    icon_gray: str

    def name(self, lang: str) -> str:
        return _pick(self.names, lang) or self.api_name

    def desc(self, lang: str) -> str:
        return _pick(self.descs, lang) or ""


def _pick(texts: dict[str, str], lang: str) -> str | None:
    for key in (lang, "english"):
        if texts.get(key):
            return texts[key]
    for k, v in texts.items():
        if k != "token" and v:
            return v
    return None


def _texts(value) -> dict[str, str]:
    if isinstance(value, dict):
        return {str(k): str(v) for k, v in value.items()}
    if value in (None, ""):
        return {}
    return {"english": str(value)}


def _ci(d: dict, key: str):
    key = key.lower()
    for k, v in d.items():
        if str(k).lower() == key:
            return v
    return None


def schema_path(stats_dir: Path, appid: int) -> Path:
    return stats_dir / f"UserGameStatsSchema_{appid}.bin"


def load_schema(path: Path, appid: int) -> list[AchievementDef]:
    data = vdf.binary_loads(path.read_bytes())
    stats = _ci(data.get(str(appid), {}), "stats") or {}
    defs: list[AchievementDef] = []
    for stat_key, stat in stats.items():
        if not isinstance(stat, dict) or not str(stat_key).isdigit():
            continue
        bits = _ci(stat, "bits")
        if not isinstance(bits, dict):
            continue
        for bit_key, bit in bits.items():
            if not isinstance(bit, dict) or not str(bit_key).isdigit():
                continue
            display = bit.get("display") or {}
            defs.append(
                AchievementDef(
                    api_name=str(bit.get("name", f"{stat_key}_{bit_key}")),
                    stat_id=int(stat_key),
                    bit=int(bit_key),
                    names=_texts(display.get("name")),
                    descs=_texts(display.get("desc")),
                    hidden=str(display.get("hidden", "0")).strip().lower() in ("1", "true"),
                    icon=str(display.get("icon", "")),
                    icon_gray=str(display.get("icon_gray", "")),
                )
            )
    return sorted(defs, key=lambda d: (d.stat_id, d.bit))


def schema_game_name(path: Path, appid: int) -> str | None:
    """Game name stored in the local schema (not every schema has one; ignores internal names)."""
    try:
        data = vdf.binary_loads(path.read_bytes())
    except Exception:
        return None
    name = str((data.get(str(appid)) or {}).get("gamename") or "").strip()
    if not name or name.startswith("ValveTestApp"):
        return None
    return name
