"""Incremental library sync (Steam Web API + local files)."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QObject, Signal

from guide2achieve.services.library_db import LibraryDb
from guide2achieve.services.ratelimit import RateLimiter, call_with_retry
from guide2achieve.services.steam_api import OwnedGame, SchemaAchievement, SteamApiError
from guide2achieve.steam.paths import game_name
from guide2achieve.steam.schema import load_schema, schema_game_name, schema_path
from guide2achieve.steam.userstats import UserStatsError, load_unlocks, parse_userstats_name

_STOP_KINDS = ("invalid_key", "profile_private")  # only on account calls (profile / game list)
_GAME_STOP_KINDS = ("profile_private",)            # per game: a 401/403 from one app never breaks the sync
_DEFAULT = object()


@dataclass
class SyncReport:
    games: int = 0
    synced: int = 0
    skipped: int = 0
    error_kind: str | None = None
    cancelled: bool = False


class LibrarySync:
    def __init__(self, api, db: LibraryDb, rarity, sdir: Path, account_id: int, root: Path | None = None,
                 limiter=_DEFAULT, sleep=time.sleep, now=time.time, lang: str = "english") -> None:
        self._lang = lang
        self._api = api
        self._db = db
        self._rarity = rarity
        self._sdir = sdir
        self._account = account_id
        self._root = root
        self._limiter = RateLimiter(4.0) if limiter is _DEFAULT else limiter  # None = no limit (tests)
        self._sleep = sleep
        self._now = now

    def _call(self, fn):
        if self._limiter is not None:
            self._limiter.wait()
        return call_with_retry(fn, sleep=self._sleep)

    # ---------- arquivos locais ----------
    def _local_files(self) -> list[tuple[int, Path]]:
        out = []
        for path in sorted(self._sdir.glob(f"UserGameStats_{self._account}_*.bin")):
            parsed = parse_userstats_name(path.name)
            if parsed and parsed[0] == self._account:
                out.append((parsed[1], path))
        return out

    def _merge_locals(self, create_missing: bool) -> None:
        known = {g.appid: g for g in self._db.games()}
        for appid, path in self._local_files():
            try:
                defs = load_schema(schema_path(self._sdir, appid), appid)
                unlocks = load_unlocks(path)
            except (OSError, UserStatsError, Exception):
                continue
            if create_missing and (appid not in known or known[appid].has_achievements is None):
                name = game_name(self._root, appid) if self._root else f"App {appid}"
                if name == f"App {appid}":  # game not installed: try the name from the local schema
                    name = schema_game_name(schema_path(self._sdir, appid), appid) or name
                self._db.upsert_games([OwnedGame(appid, name, 0, 0)])
                self._db.set_schema(appid, [SchemaAchievement(d.api_name, d.name(self._lang), d.desc(self._lang),
                                                              d.hidden, d.icon, d.icon_gray) for d in defs])
                try:
                    self._db.set_percentages(appid, self._rarity.percentages(appid))
                except Exception:
                    pass
            self._db.fill_descriptions(appid, {d.api_name: d.desc(self._lang) for d in defs})
            by_key = {(d.stat_id, d.bit): d.api_name for d in defs}
            self._db.merge_local(appid, {by_key[k]: ts for k, ts in unlocks.items() if k in by_key})

    def sync_local_only(self) -> None:
        self._merge_locals(create_missing=True)

    # ---------- API ----------
    def run(self, progress: Callable[[int, int], None] = lambda d, t: None,
            cancelled: Callable[[], bool] = lambda: False) -> SyncReport:
        report = SyncReport()
        if self._api is None:
            self.sync_local_only()
            return report
        try:
            try:
                prof = self._call(self._api.profile)
                self._db.set_meta("persona", prof.persona)
                self._db.set_meta("avatar", prof.avatar_url)
            except SteamApiError as e:
                if e.kind in _STOP_KINDS:
                    raise
            games = self._call(self._api.owned_games)
            self._db.upsert_games(games)
            report.games = len(games)

            schema_jobs = self._db.needs_schema()
            done = 0
            total = len(schema_jobs) + len(self._db.needs_player())
            for appid in schema_jobs:
                if cancelled():
                    report.cancelled = True
                    return report
                try:
                    self._db.set_schema(appid, self._call(lambda a=appid: self._api.schema(a)))
                except SteamApiError as e:
                    if e.kind in _GAME_STOP_KINDS:
                        raise
                    if e.kind in ("no_stats", "invalid_key"):
                        self._db.set_schema(appid, [])  # app without an accessible schema: treat it as having no achievements
                    else:
                        report.skipped += 1
                done += 1
                progress(done, total)

            player_jobs = self._db.needs_player()
            total = done + len(player_jobs)
            for appid in player_jobs:
                if cancelled():
                    report.cancelled = True
                    return report
                try:
                    unlocks = self._call(lambda a=appid: self._api.player_achievements(a))
                    try:
                        self._db.set_percentages(appid, self._rarity.percentages(appid))
                    except Exception:
                        pass
                    self._db.set_player(appid, unlocks, int(self._now()))
                    report.synced += 1
                except SteamApiError as e:
                    if e.kind in _GAME_STOP_KINDS:
                        raise
                    if e.kind == "no_stats":
                        self._db.set_schema(appid, [])
                    else:
                        report.skipped += 1
                done += 1
                progress(done, total)
            progress(total, total)
            self._db.set_meta("last_full_sync", str(int(self._now())))
        except SteamApiError as e:
            report.error_kind = e.kind
        finally:
            self._merge_locals(create_missing=report.error_kind is not None)
        return report


class SyncWorker(QObject):
    progress = Signal(int, int)
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, sync: LibrarySync) -> None:
        super().__init__()
        self._sync = sync
        self._cancel = threading.Event()
        self._thread: threading.Thread | None = None

    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        if self.is_running():
            return
        self._cancel.clear()
        self._thread = threading.Thread(target=self._run, daemon=True, name="g2a-sync")
        self._thread.start()

    def cancel(self) -> None:
        self._cancel.set()

    def _emit(self, signal, *args) -> None:
        try:
            signal.emit(*args)
        except RuntimeError:  # the owner was destroyed while syncing
            self._cancel.set()

    def _run(self) -> None:
        try:
            report = self._sync.run(progress=lambda d, t: self._emit(self.progress, d, t),
                                    cancelled=self._cancel.is_set)
        except Exception as e:  # nunca derruba o app
            self._emit(self.failed, type(e).__name__)
            return
        if report.error_kind:
            self._emit(self.failed, report.error_kind)
        self._emit(self.finished, report)
