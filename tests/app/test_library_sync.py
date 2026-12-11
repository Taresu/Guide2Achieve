from collections import Counter

from guide2achieve.app.library_sync import LibrarySync, SyncWorker
from guide2achieve.services.library_db import LibraryDb
from guide2achieve.services.steam_api import OwnedGame, Profile, SchemaAchievement, SteamApiError


class FakeApi:
    def __init__(self, games, schemas, players, fail=None):
        self.games, self.schemas, self.players, self.fail = games, schemas, players, fail or {}
        self.calls = Counter()

    def _maybe_fail(self, what, appid=None):
        err = self.fail.get((what, appid)) or self.fail.get(what)
        if err:
            raise SteamApiError(err)

    def profile(self):
        self.calls["profile"] += 1
        return Profile(7, "Fire", "https://a/x.jpg")

    def owned_games(self):
        self.calls["owned"] += 1
        self._maybe_fail("owned")
        return list(self.games)

    def schema(self, appid):
        self.calls[f"schema{appid}"] += 1
        self._maybe_fail("schema", appid)
        return self.schemas.get(appid, [])

    def player_achievements(self, appid):
        self.calls[f"player{appid}"] += 1
        self._maybe_fail("player", appid)
        return self.players.get(appid, {})


class Rarity:
    def percentages(self, appid):
        return {"A": 50.0, "B": 3.0}


def sch(*names):
    return [SchemaAchievement(n, n, "", False, "", "") for n in names]


def sync(tmp_path, api, **kw):
    db = LibraryDb(tmp_path / "db.sqlite3")
    s = LibrarySync(api, db, Rarity(), tmp_path, 5, root=tmp_path, limiter=None, sleep=lambda s: None,
                    now=lambda: 1000, **kw)
    return db, s


def test_full_sync_populates_and_second_run_is_incremental(tmp_path):
    api = FakeApi([OwnedGame(10, "Game", 5, 900)], {10: sch("A", "B")}, {10: {"A": 50, "B": None}})
    db, s = sync(tmp_path, api)
    rep = s.run()
    assert rep.error_kind is None and rep.synced == 1
    g = db.games()[0]
    assert (g.name, g.total, g.unlocked) == ("Game", 2, 1)
    assert {a.api_name: a.percent for a in db.achievements(10)} == {"A": 50.0, "B": 3.0}
    assert db.get_meta("persona") == "Fire" and db.get_meta("last_full_sync") == "1000"
    api.calls.clear()
    s.run()
    assert api.calls == Counter({"profile": 1, "owned": 1})


def test_games_without_achievements_are_marked_and_skipped(tmp_path):
    api = FakeApi([OwnedGame(20, "NoAch", 0, 0), OwnedGame(30, "NoStats", 0, 0)], {20: []}, {},
                  fail={("schema", 30): "no_stats"})
    db, s = sync(tmp_path, api)
    s.run()
    assert {g.appid: g.has_achievements for g in db.games()} == {20: False, 30: False}
    assert api.calls["player20"] == 0 and api.calls["player30"] == 0


def test_sync_private_profile_reports_and_keeps_local(tmp_path, make_schema, make_userstats):
    make_schema(10, [{"stat": 1, "bit": 0, "name": "A"}])
    make_userstats(5, 10, {1: {"data": 1, "times": {0: 77}}})
    api = FakeApi([OwnedGame(10, "Game", 5, 900)], {10: sch("A")}, {}, fail={("player", 10): "profile_private"})
    db, s = sync(tmp_path, api)
    rep = s.run()
    assert rep.error_kind == "profile_private"
    assert {a.api_name: a.unlocked_at for a in db.achievements(10)} == {"A": 77}


def test_cancel_midway_keeps_progress_and_resumes(tmp_path):
    games = [OwnedGame(i, f"G{i}", 1, 900) for i in (1, 2, 3)]
    api = FakeApi(games, {i: sch("A") for i in (1, 2, 3)}, {i: {"A": None} for i in (1, 2, 3)})
    db, s = sync(tmp_path, api)
    done = []
    s.run(progress=lambda d, t: done.append(d), cancelled=lambda: len(done) >= 2)
    first = sum(api.calls[k] for k in api.calls if k.startswith(("schema", "player")))
    assert 0 < first < 6 and db.get_meta("last_full_sync") is None
    api.calls.clear()
    s.run()
    second = sum(api.calls[k] for k in api.calls if k.startswith(("schema", "player")))
    assert first + second == 6  # nada repetido
    assert db.get_meta("last_full_sync") == "1000"


def test_progress_reports_counts(tmp_path):
    api = FakeApi([OwnedGame(1, "G", 1, 900)], {1: sch("A")}, {1: {"A": 1}})
    db, s = sync(tmp_path, api)
    seen = []
    s.run(progress=lambda d, t: seen.append((d, t)))
    assert seen[-1][0] == seen[-1][1] and seen[-1][1] >= 1


def test_invalid_key_reported(tmp_path):
    api = FakeApi([], {}, {}, fail={"owned": "invalid_key"})
    db, s = sync(tmp_path, api)
    assert s.run().error_kind == "invalid_key"


def test_local_only_without_key(tmp_path, make_schema, make_userstats):
    make_schema(10, [{"stat": 1, "bit": 0, "name": "A", "en": "Ay"}, {"stat": 1, "bit": 1, "name": "B"}])
    make_userstats(5, 10, {1: {"data": 1, "times": {0: 77}}})
    db, s = sync(tmp_path, None)
    rep = s.run()
    g = db.games()[0]
    assert (g.appid, g.name, g.total, g.unlocked) == (10, "App 10", 2, 1) and rep.error_kind is None


def test_worker_emits_finished(qtbot, tmp_path):
    api = FakeApi([OwnedGame(1, "G", 1, 900)], {1: sch("A")}, {1: {"A": 1}})
    db, s = sync(tmp_path, api)
    w = SyncWorker(s)
    with qtbot.waitSignal(w.finished, timeout=3000) as sig:
        w.start()
    assert sig.args[0].synced == 1


def test_local_only_uses_schema_game_name(tmp_path):
    import vdf

    (tmp_path / "UserGameStatsSchema_11.bin").write_bytes(vdf.binary_dumps(
        {"11": {"gamename": "Hades", "stats": {"1": {"bits": {"0": {"name": "A", "display": {"name": "A"}}}}}}}))
    import os
    p = tmp_path / "UserGameStats_5_11.bin"
    p.write_bytes(vdf.binary_dumps({"cache": {"1": {"data": 1, "AchievementTimes": {"0": 9}}}}))
    db, s = sync(tmp_path, None)
    s.run()
    assert [g.name for g in db.games()] == ["Hades"]


def test_per_game_403_never_stops_the_sync(tmp_path):
    games = [OwnedGame(1, "Beta", 1, 900), OwnedGame(2, "Normal", 1, 900)]
    api = FakeApi(games, {2: sch("A")}, {2: {"A": 7}},
                  fail={("schema", 1): "invalid_key", ("player", 2): None})
    db, s = sync(tmp_path, api)
    rep = s.run()
    assert rep.error_kind is None and rep.synced == 1
    assert {g.appid: g.has_achievements for g in db.games()} == {1: False, 2: True}
    assert db.get_meta("last_full_sync") == "1000"


def test_player_403_skips_that_game_only(tmp_path):
    games = [OwnedGame(1, "A", 1, 900), OwnedGame(2, "B", 1, 900)]
    api = FakeApi(games, {1: sch("A"), 2: sch("A")}, {2: {"A": 7}}, fail={("player", 1): "invalid_key"})
    db, s = sync(tmp_path, api)
    rep = s.run()
    assert rep.error_kind is None and rep.synced == 1 and rep.skipped == 1


def test_hidden_descriptions_come_from_local_schema(tmp_path, make_schema, make_userstats):
    make_schema(10, [{"stat": 1, "bit": 0, "name": "A", "hidden": 1, "desc": "Secret text"}])
    make_userstats(5, 10, {1: {"data": 0, "times": {}}})
    api = FakeApi([OwnedGame(10, "Game", 5, 900)], {10: [SchemaAchievement("A", "A", "", True, "", "")]}, {10: {"A": None}})
    db, s = sync(tmp_path, api)
    s.run()
    assert [a.description for a in db.achievements(10)] == ["Secret text"]
