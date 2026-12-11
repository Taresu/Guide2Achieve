"""Progress toward countable achievements ("kill 100 enemies" -> 37/100).

Sources, in order: the link Steam publishes in the local schema, a curated map shipped with
the app, and a count the player keeps by hand. Only pending achievements get progress.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from guide2achieve.services.http import atomic_write
from guide2achieve.steam.schema import AchievementDef, StatDef

Source = Literal["steam", "mapped", "manual"]


@dataclass(frozen=True)
class Progress:
    current: int
    target: int | None
    source: Source

    def text(self) -> str:
        return f"{self.current}/{self.target}" if self.target else str(self.current)

    def fraction(self) -> float | None:
        return min(1.0, self.current / self.target) if self.target else None


@dataclass(frozen=True)
class MapEntry:
    stat: str | None
    target: int


def default_map_path() -> Path:
    return Path(__file__).resolve().parent.parent / "assets" / "progress_map.json"


def load_progress_map(path: Path) -> dict[int, dict[str, MapEntry]]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    out: dict[int, dict[str, MapEntry]] = {}
    for appid, entries in raw.items() if isinstance(raw, dict) else ():
        if str(appid).startswith("_") or not str(appid).isdigit() or not isinstance(entries, dict):
            continue
        game: dict[str, MapEntry] = {}
        for api, e in entries.items():
            if not isinstance(e, dict) or isinstance(e.get("target"), bool) or not isinstance(e.get("target"), int):
                continue
            stat = e.get("stat")
            game[str(api)] = MapEntry(str(stat) if stat else None, e["target"])
        if game:
            out[int(appid)] = game
    return out


class ManualProgress:
    """Counts the player keeps by hand, saved as {"<appid>": {"<api_name>": n}}."""

    def __init__(self, path: Path) -> None:
        self._path = path
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raw = {}
        self._data: dict[str, dict[str, int]] = {}
        for appid, counts in raw.items() if isinstance(raw, dict) else ():
            if isinstance(counts, dict):
                self._data[str(appid)] = {str(k): v for k, v in counts.items()
                                          if isinstance(v, int) and not isinstance(v, bool) and v > 0}

    def get(self, appid: int, api_name: str) -> int:
        return self._data.get(str(appid), {}).get(api_name, 0)

    def for_app(self, appid: int) -> dict[str, int]:
        return dict(self._data.get(str(appid), {}))

    def step(self, appid: int, api_name: str, delta: int) -> int:
        value = max(0, self.get(appid, api_name) + delta)
        game = self._data.setdefault(str(appid), {})
        if value:
            game[api_name] = value
        else:
            game.pop(api_name, None)
        self._save()
        return value

    def clear(self, appid: int, api_name: str) -> None:
        if api_name in self._data.get(str(appid), {}):
            self._data[str(appid)].pop(api_name)
            self._save()

    def _save(self) -> None:
        data = {k: v for k, v in self._data.items() if v}
        self._path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write(self._path, json.dumps(data, indent=2, sort_keys=True).encode("utf-8"))


def _clamp(value: float, low: float, high: float) -> int:
    return round(min(max(value, low), high))


def resolve_progress(defs: list[AchievementDef], stat_defs: dict[str, StatDef], values: dict[int, float],
                     unlocks: dict[tuple[int, int], int], mapping: dict[str, MapEntry],
                     manual: dict[str, int]) -> dict[str, Progress]:
    out: dict[str, Progress] = {}
    for d in defs:
        if (d.stat_id, d.bit) in unlocks:
            continue
        link = d.progress
        if link is not None and link.stat_name in stat_defs:
            stat = stat_defs[link.stat_name]
            current = _clamp(values.get(stat.stat_id, stat.default), link.min_val, link.max_val)
            out[d.api_name] = Progress(current, round(link.max_val), "steam")
            continue
        entry = mapping.get(d.api_name)
        if entry is not None and entry.stat and entry.stat in stat_defs:
            stat = stat_defs[entry.stat]
            out[d.api_name] = Progress(_clamp(values.get(stat.stat_id, stat.default), 0, entry.target),
                                       entry.target, "mapped")
            continue
        count = manual.get(d.api_name, 0)
        if entry is not None or count:
            out[d.api_name] = Progress(count, entry.target if entry else None, "manual")
    return out
