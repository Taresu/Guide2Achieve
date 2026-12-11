from guide2achieve.core.tiers import RarityBand, Tier
from guide2achieve.services.library_db import LibraryDb, db_path
from guide2achieve.services.steam_api import OwnedGame, SchemaAchievement


def make(tmp_path):
    db = LibraryDb(tmp_path / "l.sqlite3")
    db.upsert_games([OwnedGame(10, "Game", 60, 500), OwnedGame(20, "NoAch", 0, 0)])
    db.set_schema(10, [SchemaAchievement("A", "Aa", "da", False, "a.jpg", "ag.jpg"),
                       SchemaAchievement("B", "Bb", "db", True, "b.jpg", "bg.jpg")])
    db.set_schema(20, [])
    return db


def test_games_progress_and_flags(tmp_path):
    db = make(tmp_path)
    db.set_percentages(10, {"A": 80.0, "B": 2.0})
    db.set_player(10, {"A": 100, "B": None}, 600)
    g = {x.appid: x for x in db.games()}
    assert (g[10].total, g[10].unlocked, g[10].has_achievements) == (2, 1, True)
    assert g[10].by_tier[Tier.BRONZE] == (1, 1) and g[10].by_tier[Tier.GOLD] == (0, 1)
    assert g[20].has_achievements is False and g[20].total == 0


def test_merge_union_keeps_unlock_from_api_and_earliest_date(tmp_path):
    db = make(tmp_path)
    db.set_player(10, {"A": 300, "B": None}, 600)   # API: A obtida em 300 (Steam Deck)
    db.merge_local(10, {"B": 400, "A": 900})         # local file: B unlocked; A with a later date
    a = {x.api_name: x for x in db.achievements(10)}
    assert a["A"].unlocked_at == 300 and a["B"].unlocked_at == 400
    db.set_player(10, {"A": 300, "B": None}, 700)   # API doesn't know about B yet: it must not "un-unlock" it
    assert {x.api_name: x.unlocked_at for x in db.achievements(10)}["B"] == 400


def test_schema_update_keeps_unlocks_and_drops_removed(tmp_path):
    db = make(tmp_path)
    db.set_player(10, {"A": 300, "B": None}, 600)
    db.set_schema(10, [SchemaAchievement("A", "Novo nome", "", False, "a.jpg", "ag.jpg")])
    a = db.achievements(10)
    assert [(x.api_name, x.name, x.unlocked_at) for x in a] == [("A", "Novo nome", 300)]


def test_needs_schema_and_player(tmp_path):
    db = make(tmp_path)
    db.upsert_games([OwnedGame(30, "Novo", 0, 0)])
    assert db.needs_schema() == [30]
    assert db.needs_player() == [10]
    db.set_player(10, {}, 600)
    assert db.needs_player() == []
    db.upsert_games([OwnedGame(10, "Game", 90, 700)])  # played after the last sync
    assert db.needs_player() == [10]


def test_meta_and_hidden_next(tmp_path):
    db = make(tmp_path)
    assert db.get_meta("x") is None
    db.set_meta("x", "1")
    assert db.get_meta("x") == "1"
    assert db.hidden_next() == set()
    db.set_hidden_next({10, 20})
    assert LibraryDb(tmp_path / "l.sqlite3").hidden_next() == {10, 20}  # persiste


def test_achievements_carry_game_name_and_tier(tmp_path):
    db = make(tmp_path)
    db.set_percentages(10, {"A": 4.0})
    a = {x.api_name: x for x in db.achievements()}
    assert a["A"].game == "Game" and a["A"].tier is Tier.GOLD and a["A"].band is RarityBand.ULTRA_RARE
    assert a["B"].percent is None and a["B"].tier is Tier.BRONZE and a["B"].hidden


def test_db_path_per_account(tmp_path, monkeypatch):
    import guide2achieve.services.library_db as m

    monkeypatch.setattr(m, "cache_dir", lambda: tmp_path)
    assert db_path(7656) == tmp_path / "library-7656.sqlite3"


def test_empty_api_description_keeps_the_known_one(tmp_path):
    """The Web API omits hidden achievements' descriptions: never erase one we already have."""
    db = make(tmp_path)
    db.set_schema(10, [SchemaAchievement("A", "Aa", "da", False, "a.jpg", "ag.jpg"),
                       SchemaAchievement("B", "Bb", "", True, "b.jpg", "bg.jpg")])
    assert {a.api_name: a.description for a in db.achievements(10)} == {"A": "da", "B": "db"}


def test_fill_descriptions_only_where_missing(tmp_path):
    db = make(tmp_path)
    db.set_schema(10, [SchemaAchievement("C", "Cc", "", True, "", "")])
    db.set_schema(10, [SchemaAchievement("A", "Aa", "da", False, "", ""), SchemaAchievement("C", "Cc", "", True, "", "")])
    db.fill_descriptions(10, {"A": "other", "C": "local desc"})
    assert {a.api_name: a.description for a in db.achievements(10)} == {"A": "da", "C": "local desc"}
