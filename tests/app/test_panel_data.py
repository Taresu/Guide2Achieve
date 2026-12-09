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
