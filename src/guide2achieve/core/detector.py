"""Compares the state saved by Steam with the last known one and emits events."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from guide2achieve.steam.schema import AchievementDef
from guide2achieve.steam.userstats import (
    Unlocks, UserStatsError, load_unlocks, parse_userstats_name,
)

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class UnlockEvent:
    appid: int
    achievement: AchievementDef | None
    api_name: str
    unlocked_at: int


@dataclass(frozen=True)
class PlatinumEvent:
    appid: int
    total: int


Event = UnlockEvent | PlatinumEvent


class StatsDiffer:
    def __init__(
        self,
        stats_dir: Path,
        account_id: int,
        schema_for: Callable[[int], list[AchievementDef]],
        now: Callable[[], float] = time.time,
        max_age: int = 600,
    ) -> None:
        self._dir = stats_dir
        self._account = account_id
        self._schema_for = schema_for
        self._now = now
        self._max_age = max_age
        self._snapshot: dict[int, Unlocks] = {}
        self._mtimes: dict[Path, int] = {}
        self._warned: dict[Path, str] = {}

    def _warn_once(self, path: Path, message: str) -> None:
        # the scan retries every 2 s: only record it when the reason changes
        if self._warned.get(path) != message:
            self._warned[path] = message
            log.warning("%s: %s", path.name, message)

    def _files(self) -> list[Path]:
        return sorted(self._dir.glob(f"UserGameStats_{self._account}_*.bin"))

    def prime(self) -> None:
        for path in self._files():
            parsed = parse_userstats_name(path.name)
            if parsed is None:
                continue
            try:
                mtime = path.stat().st_mtime_ns
                self._snapshot[parsed[1]] = load_unlocks(path)
                self._mtimes[path] = mtime
            except (OSError, UserStatsError):
                continue

    def scan(self) -> list[Event]:
        events: list[Event] = []
        for path in self._files():
            try:
                mtime = path.stat().st_mtime_ns
            except OSError:
                continue
            if self._mtimes.get(path) != mtime:
                events.extend(self.check(path))
        return events

    def check(self, path: Path) -> list[Event]:
        parsed = parse_userstats_name(path.name)
        if parsed is None or parsed[0] != self._account:
            return []
        appid = parsed[1]
        try:
            mtime = path.stat().st_mtime_ns
            current = load_unlocks(path)
        except (OSError, UserStatsError) as exc:
            self._warn_once(path, f"read failed, will retry ({exc})")
            return []  # keep the snapshot; retry on the next change/scan
        try:
            schema = self._schema_for(appid)
        except Exception as exc:
            self._warn_once(path, f"schema unavailable, achievements postponed ({exc})")
            return []  # no schema: don't advance the snapshot, so it is emitted once the schema exists
        self._mtimes[path] = mtime
        self._warned.pop(path, None)
        known = appid in self._snapshot
        previous = self._snapshot.get(appid, {})
        self._snapshot[appid] = current
        if not schema:
            return []

        by_key = {(d.stat_id, d.bit): d for d in schema}
        oldest_ok = self._now() - self._max_age
        unlocks: list[UnlockEvent] = []
        for key, ts in current.items():
            if key in previous or key not in by_key:
                continue
            if ts >= oldest_ok or (ts == 0 and known):
                d = by_key[key]
                unlocks.append(UnlockEvent(appid, d, d.api_name, ts))
        unlocks.sort(key=lambda e: (e.unlocked_at, e.achievement.stat_id, e.achievement.bit))

        events: list[Event] = list(unlocks)
        all_keys = by_key.keys()
        if unlocks and all(k in current for k in all_keys) and not all(k in previous for k in all_keys):
            events.append(PlatinumEvent(appid, len(by_key)))
        return events
