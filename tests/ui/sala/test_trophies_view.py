from PySide6.QtCore import Qt

from guide2achieve.core.tiers import Tier
from guide2achieve.ui.gamepad import NavAction
from guide2achieve.ui.sala.trophies_view import TrophiesView
from tests.helpers import FakeIcons
from tests.ui.sala.helpers import ach


class FakeCovers:
    def path_for(self, appid, _icon=""):
        return None


def rows():
    return [ach(1, "a", 3.0, 100), ach(1, "b", 0.5, 200), ach(2, "c", 1.0, 900), ach(2, "s", 20.0, 900), ach(3, "p", 80.0)]


def make(qtbot, tier=Tier.GOLD, data=None):
    v = TrophiesView(FakeIcons(), FakeCovers())
    qtbot.addWidget(v)
    v.resize(1000, 700)
    v.set_rows(rows() if data is None else data)
    v.show_tier(tier)
    v.show()
    return v


def shown(v):
    return [it.ach.api_name if it.ach else it.group.game for it in v.items()]


def test_games_start_closed_and_open_one_by_one(qtbot):
    v = make(qtbot)
    assert shown(v) == ["G1", "G2"] and "3" in v.title_text() and "2" in v.title_text()
    v.click_at(0)
    assert shown(v) == ["G1", "b", "a", "G2"]
    v.grab()
    v.click_at(0)
    assert shown(v) == ["G1", "G2"]


def test_click_on_an_achievement_asks_for_its_details(qtbot):
    v, asked = make(qtbot), []
    v.open_achievement.connect(lambda appid, api: asked.append((appid, api)))
    v.click_at(0)
    v.click_at(1)
    assert asked == [(1, "b")]


def test_controller_moves_opens_switches_and_sorts(qtbot):
    v, asked = make(qtbot), []
    v.open_achievement.connect(lambda appid, api: asked.append((appid, api)))
    for act in (NavAction.DOWN, NavAction.CONFIRM, NavAction.DOWN, NavAction.CONFIRM):
        assert v.handle_nav(act)
    assert asked == [(2, "c")]
    v.handle_nav(NavAction.RIGHT)
    assert v.tier is Tier.SILVER and shown(v) == ["G2"]  # closed again
    v.handle_nav(NavAction.LEFT)
    assert v.tier is Tier.GOLD
    v.handle_nav(NavAction.SORT)
    assert v.order == "name"
    v.handle_nav(NavAction.REVEAL_ALL)
    assert len(v.items()) == 5
    v.handle_nav(NavAction.REVEAL_ALL)
    assert len(v.items()) == 2
    assert not v.handle_nav(NavAction.BACK)


def test_search_opens_what_it_finds(qtbot):
    v = make(qtbot)
    v._search.setText("nome a")
    assert shown(v) == ["G1", "a"]
    v._search.setText("")
    assert shown(v) == ["G1", "G2"]


def test_refresh_keeps_the_place(qtbot):
    v = make(qtbot)
    v.click_at(0)
    v.handle_nav(NavAction.DOWN)
    assert v.items()[v.current_index()].ach.api_name == "b"
    v.set_rows([ach(1, "new", 0.1, 999), *rows()])
    assert shown(v) == ["G1", "new", "b", "a", "G2"] and v.items()[v.current_index()].ach.api_name == "b"


def test_platinum_tab_asks_for_the_finished_games(qtbot):
    v, asked = make(qtbot), []
    v.platinums_requested.connect(lambda: asked.append(1))
    qtbot.mouseClick(v.tab(Tier.PLATINUM), Qt.LeftButton)
    assert asked == [1] and v.tier is Tier.GOLD
    qtbot.mouseClick(v.tab(Tier.BRONZE), Qt.LeftButton)
    assert v.tier is Tier.BRONZE and v.items() == [] and v.empty_visible()
    v.grab()


def test_thousands_of_trophies_open_quickly(qtbot):
    import time

    v = make(qtbot, Tier.BRONZE, [ach(i % 200, f"x{i}", 60.0, i + 1) for i in range(5000)])
    t = time.perf_counter()
    v.handle_nav(NavAction.REVEAL_ALL)
    v.grab()
    assert len(v.items()) == 5200 and time.perf_counter() - t < 1.5
