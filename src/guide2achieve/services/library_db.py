"""SQLite library database (one file per account). Per-achievement union of API and local file."""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from guide2achieve.app.settings import cache_dir
from guide2achieve.core.progress import Progress
from guide2achieve.core.tiers import RarityBand, Tier, band_for, tier_for
from guide2achieve.services.steam_api import OwnedGame, SchemaAchievement

_TIERS = (Tier.BRONZE, Tier.SILVER, Tier.GOLD)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS games(
  appid INTEGER PRIMARY KEY, name TEXT NOT NULL, playtime_min INTEGER DEFAULT 0, last_played INTEGER DEFAULT 0,
  has_achievements INTEGER, schema_synced_at INTEGER, player_synced_at INTEGER);
CREATE TABLE IF NOT EXISTS achievements(
  appid INTEGER NOT NULL, api_name TEXT NOT NULL, name TEXT, description TEXT, hidden INTEGER DEFAULT 0,
  icon TEXT, icon_gray TEXT, percent REAL, api_unlocked_at INTEGER, local_unlocked_at INTEGER,
  PRIMARY KEY(appid, api_name));
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
"""


def db_path(steamid: int) -> Path:
    return cache_dir() / f"library-{steamid}.sqlite3"


@dataclass(frozen=True)
class GameRow:
    appid: int
    name: str
    playtime_min: int
    last_played: int
    has_achievements: bool | None
    total: int
    unlocked: int
    by_tier: dict[Tier, tuple[int, int]]

    @property
    def percent(self) -> float:
        return self.unlocked * 100 / self.total if self.total else 0.0


@dataclass(frozen=True)
class AchRow:
    appid: int
    game: str
    api_name: str
    name: str
    description: str
    hidden: bool
    icon: str
    icon_gray: str
    percent: float | None
    unlocked_at: int | None
    progress: Progress | None = None  # filled from local files when the Trophy Room loads, never stored

    @property
    def tier(self) -> Tier:
        return tier_for(self.percent)

    @property
    def band(self) -> RarityBand | None:
        return band_for(self.percent)


def _earliest(a: int | None, b: int | None) -> int | None:
    vals = [v for v in (a, b) if v is not None]
    return min(vals) if vals else None


class LibraryDb:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._con = sqlite3.connect(str(path), check_same_thread=False)
        with self._lock:
            self._con.execute("PRAGMA journal_mode=WAL")
            self._con.executescript(_SCHEMA)
            self._con.commit()

    def close(self) -> None:
        with self._lock:
            self._con.close()

    # ---------- escrita ----------
    def upsert_games(self, games: list[OwnedGame]) -> None:
        with self._lock:
            self._con.executemany(
                "INSERT INTO games(appid, name, playtime_min, last_played) VALUES(?,?,?,?) "
                "ON CONFLICT(appid) DO UPDATE SET name=excluded.name, playtime_min=excluded.playtime_min, "
                "last_played=excluded.last_played",
                [(g.appid, g.name, g.playtime_min, g.last_played) for g in games])
            self._con.commit()

    def set_schema(self, appid: int, achs: list[SchemaAchievement]) -> None:
        with self._lock:
            c = self._con
            c.execute("INSERT OR IGNORE INTO games(appid, name) VALUES(?, ?)", (appid, f"App {appid}"))
            c.executemany(
                "INSERT INTO achievements(appid, api_name, name, description, hidden, icon, icon_gray) "
                "VALUES(?,?,?,?,?,?,?) ON CONFLICT(appid, api_name) DO UPDATE SET name=excluded.name, "
                # the Web API omits hidden achievements' descriptions: keep the one already known
                "description=COALESCE(NULLIF(excluded.description, ''), achievements.description), hidden=excluded.hidden, icon=excluded.icon, icon_gray=excluded.icon_gray",
                [(appid, a.api_name, a.name, a.description, int(a.hidden), a.icon, a.icon_gray) for a in achs])
            names = [a.api_name for a in achs]
            if names:
                c.execute(f"DELETE FROM achievements WHERE appid=? AND api_name NOT IN ({','.join('?' * len(names))})",
                          (appid, *names))
            else:
                c.execute("DELETE FROM achievements WHERE appid=?", (appid,))
            c.execute("UPDATE games SET has_achievements=?, schema_synced_at=? WHERE appid=?",
                      (int(bool(achs)), int(time.time()), appid))
            c.commit()

    def set_player(self, appid: int, unlocks: dict[str, int | None], synced_at: int) -> None:
        with self._lock:
            self._con.executemany("UPDATE achievements SET api_unlocked_at=? WHERE appid=? AND api_name=?",
                                  [(ts, appid, api) for api, ts in unlocks.items()])
            self._con.execute("UPDATE games SET player_synced_at=? WHERE appid=?", (synced_at, appid))
            self._con.commit()

    def fill_descriptions(self, appid: int, descs: dict[str, str]) -> None:
        """Fill descriptions only where missing (local schema covers what the Web API hides)."""
        with self._lock:
            self._con.executemany("UPDATE achievements SET description=? WHERE appid=? AND api_name=? "
                                  "AND (description IS NULL OR description='')",
                                  [(d, appid, api) for api, d in descs.items() if d])
            self._con.commit()

    def merge_local(self, appid: int, unlocks_by_api: dict[str, int]) -> None:
        with self._lock:
            self._con.executemany("UPDATE achievements SET local_unlocked_at=? WHERE appid=? AND api_name=?",
                                  [(ts, appid, api) for api, ts in unlocks_by_api.items()])
            self._con.commit()

    def set_percentages(self, appid: int, pct: dict[str, float]) -> None:
        with self._lock:
            self._con.executemany("UPDATE achievements SET percent=? WHERE appid=? AND api_name=?",
                                  [(p, appid, api) for api, p in pct.items()])
            self._con.commit()

    # ---------- reading ----------
    def achievements(self, appid: int | None = None) -> list[AchRow]:
        sql = ("SELECT a.appid, g.name, a.api_name, a.name, a.description, a.hidden, a.icon, a.icon_gray, "
               "a.percent, a.api_unlocked_at, a.local_unlocked_at FROM achievements a JOIN games g USING(appid)")
        args: tuple = ()
        if appid is not None:
            sql += " WHERE a.appid=?"
            args = (appid,)
        sql += " ORDER BY a.appid, a.rowid"
        with self._lock:
            rows = self._con.execute(sql, args).fetchall()
        return [AchRow(r[0], r[1], r[2], r[3] or r[2], r[4] or "", bool(r[5]), r[6] or "", r[7] or "",
                       r[8], _earliest(r[9], r[10])) for r in rows]

    def games(self) -> list[GameRow]:
        with self._lock:
            rows = self._con.execute(
                "SELECT appid, name, playtime_min, last_played, has_achievements FROM games").fetchall()
        per_game: dict[int, list[AchRow]] = {}
        for a in self.achievements():
            per_game.setdefault(a.appid, []).append(a)
        out = []
        for appid, name, playtime, last_played, has in rows:
            achs = per_game.get(appid, [])
            by_tier = {t: (sum(a.unlocked_at is not None for a in achs if a.tier is t),
                           sum(a.tier is t for a in achs)) for t in _TIERS}
            out.append(GameRow(appid, name, playtime or 0, last_played or 0, None if has is None else bool(has),
                               len(achs), sum(a.unlocked_at is not None for a in achs), by_tier))
        return out

    def needs_schema(self) -> list[int]:
        with self._lock:
            return [r[0] for r in self._con.execute(
                "SELECT appid FROM games WHERE schema_synced_at IS NULL ORDER BY appid")]

    def needs_player(self) -> list[int]:
        with self._lock:
            return [r[0] for r in self._con.execute(
                "SELECT appid FROM games WHERE has_achievements=1 AND "
                "(player_synced_at IS NULL OR last_played > player_synced_at) ORDER BY appid")]

    def get_meta(self, key: str) -> str | None:
        with self._lock:
            row = self._con.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return row[0] if row else None

    def set_meta(self, key: str, value: str) -> None:
        with self._lock:
            self._con.execute("INSERT INTO meta(key, value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                              (key, value))
            self._con.commit()

    def hidden_next(self) -> set[int]:
        raw = self.get_meta("hidden_next")
        try:
            return {int(x) for x in json.loads(raw)} if raw else set()
        except (ValueError, TypeError):
            return set()

    def set_hidden_next(self, ids: set[int]) -> None:
        self.set_meta("hidden_next", json.dumps(sorted(ids)))
