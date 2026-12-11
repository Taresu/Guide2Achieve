from guide2achieve.app.panel_data import PanelData, load_panel_data, pick_appid
from guide2achieve.core.tiers import Tier


class Rarity:
    def __init__(self, data=None, boom=False):
        self.data, self.boom = data or {}, boom

    def percentages(self, appid):
        if self.boom:
            raise RuntimeError("offline")
        return self.data


def test_pick_running_game_with_schema(tmp_path, make_schema, make_userstats):
    make_schema(10, [{"stat": 1, "bit": 0, "name": "A"}])
    make_userstats(5, 20, {1: {"data": 0}})
    assert pick_appid(tmp_path, 5, 10) == (10, True)


def test_pick_falls_back_to_last_played_with_schema(tmp_path, make_schema, make_userstats):
    make_schema(20, [{"stat": 1, "bit": 0, "name": "A"}])
    make_userstats(5, 20, {1: {"data": 0}})
    make_userstats(5, 30, {1: {"data": 0}})  # most recent, but without a schema
    make_userstats(6, 20, {1: {"data": 0}})  # another account
    assert pick_appid(tmp_path, 5, 99) == (20, False)
    assert pick_appid(tmp_path, 5, None) == (20, False)
    assert pick_appid(tmp_path / "vazio", 5, None) is None


def test_load_panel_data(tmp_path, make_schema, make_userstats):
    make_schema(10, [{"stat": 1, "bit": 0, "name": "A", "en": "Ay"}])
    make_userstats(5, 10, {1: {"data": 1, "times": {0: 7}}})
    data = load_panel_data(tmp_path, tmp_path, 5, 10, True, Rarity({"A": 3.0}), "english")
    assert isinstance(data, PanelData)
    assert (data.appid, data.game, data.is_running) == (10, "App 10", True)
    assert data.rows[0].name == "Ay" and data.rows[0].unlocked_at == 7 and data.rows[0].tier is Tier.GOLD


def test_load_panel_data_without_stats_or_rarity(tmp_path, make_schema):
    make_schema(10, [{"stat": 1, "bit": 0, "name": "A"}])
    data = load_panel_data(tmp_path, tmp_path, 5, 10, False, Rarity(boom=True), "english")
    assert len(data.rows) == 1 and data.rows[0].unlocked_at is None and data.rows[0].tier is Tier.BRONZE


def test_pick_prefers_newest_running_game_with_schema(tmp_path, make_schema, make_userstats):
    make_schema(10, [{"stat": 1, "bit": 0, "name": "A"}])
    make_schema(20, [{"stat": 1, "bit": 0, "name": "A"}])
    make_userstats(5, 20, {1: {"data": 0}})
    # 431960 (Wallpaper Engine restarted, no schema) is the newest; game 10 is running
    assert pick_appid(tmp_path, 5, [431960, 10]) == (10, True)
    assert pick_appid(tmp_path, 5, []) == (20, False)


def test_rows_carry_steam_progress(tmp_path, make_schema, make_userstats):
    from guide2achieve.core.progress import Progress

    make_schema(10, [{"stat": 1, "bit": 0, "name": "KILL_100", "progress": {"stat": "kills", "max": 100}}],
                [{"id": 5, "name": "kills"}])
    make_userstats(5, 10, {1: {"data": 0}, 5: {"data": 37}})
    data = load_panel_data(tmp_path, tmp_path, 5, 10, True, Rarity(), "english")
    assert data.rows[0].progress == Progress(37, 100, "steam")


def test_rows_carry_curated_manual_target(tmp_path, make_schema):
    from guide2achieve.core.progress import ManualProgress, MapEntry, Progress

    make_schema(10, [{"stat": 1, "bit": 0, "name": "BOOKWORM"}])
    manual = ManualProgress(tmp_path / "manual_progress.json")
    manual.step(10, "BOOKWORM", 4)
    data = load_panel_data(tmp_path, tmp_path, 5, 10, True, Rarity(), "english",
                           progress_map={10: {"BOOKWORM": MapEntry(None, 30)}}, manual=manual)
    assert data.rows[0].progress == Progress(4, 30, "manual")


def test_unlock_clears_manual_count(tmp_path, make_schema, make_userstats):
    from guide2achieve.core.progress import ManualProgress

    make_schema(10, [{"stat": 1, "bit": 0, "name": "A"}])
    make_userstats(5, 10, {1: {"data": 1, "times": {0: 7}}})
    manual = ManualProgress(tmp_path / "manual_progress.json")
    manual.step(10, "A", 5)
    data = load_panel_data(tmp_path, tmp_path, 5, 10, True, Rarity(), "english", manual=manual)
    assert data.rows[0].progress is None
    assert manual.get(10, "A") == 0


def test_unreadable_stats_flag_the_data(tmp_path, make_schema):
    make_schema(10, [{"stat": 1, "bit": 0, "name": "A"}])
    (tmp_path / "UserGameStats_5_10.bin").write_bytes(b"\x00\x01")      # read mid-write
    data = load_panel_data(tmp_path, tmp_path, 5, 10, True, Rarity(), "english")
    assert data.stats_ok is False


def test_rows_carry_unknown_progress(tmp_path, make_schema, make_userstats):
    make_schema(10, [{"stat": 1, "bit": 0, "name": "COINS", "desc": "Have 1,000,000 coins"},
                     {"stat": 1, "bit": 1, "name": "ROOM", "desc": "Find every room"}])
    make_userstats(5, 10, {1: {"data": 0}})
    data = load_panel_data(tmp_path, tmp_path, 5, 10, True, Rarity(), "english")
    by = {r.api_name: r for r in data.rows}
    assert by["COINS"].progress.source == "unknown" and by["COINS"].progress.target == 1_000_000
    assert by["ROOM"].progress is None
