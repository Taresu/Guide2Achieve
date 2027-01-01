from guide2achieve.services.icons import CoverCache
from guide2achieve.ui.gamepad import NavAction
from guide2achieve.ui.sala.games_view import GamesView
from tests.helpers import FakeIcons
from tests.ui.sala.helpers import library


class FakeCovers:
    def path_for(self, appid, _icon=""):
        return None


def test_games_view_filters_and_opens_game(qtbot):
    v = GamesView(FakeIcons(), FakeCovers())
    qtbot.addWidget(v)
    v.set_data(*library())
    assert v.names() == ["Completo", "Almost", "Started", "Novo"]          # % complete descending
    v.set_filter("in_progress")
    assert v.names() == ["Almost", "Started"]
    v.set_filter("all")
    v.handle_nav(NavAction.RIGHT)                                          # move to the 2nd card
    v.handle_nav(NavAction.CONFIRM)
    assert v.showing_game() and v.panel.header_text().startswith("Last game: Almost") is False
    assert "Almost" in v.panel.header_text()
    v.panel.handle_nav(NavAction.BACK)
    assert not v.showing_game()
    v.open_game(2)
    assert v.showing_game() and "Started" in v.panel.header_text()
    v.grab()


def test_cover_cache_downloads_once(tmp_path):
    calls = []
    c = CoverCache(tmp_path, get=lambda u: calls.append(u) or b"JPG")
    p1 = c.path_for(10)
    p2 = c.path_for(10)
    assert p1 == p2 and p1.read_bytes() == b"JPG" and len(calls) == 1
    assert calls[0] == "https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/10/header.jpg"


def test_closing_the_platinum_does_not_leave_the_game_page(qtbot):
    """The same B / Esc that is held to close the scene reaches the Trophy Room too."""
    playing = [True]
    v = GamesView(FakeIcons(), FakeCovers(), busy=lambda: playing[0])
    qtbot.addWidget(v)
    v.set_data(*library())
    v.open_game(3)
    v.handle_nav(NavAction.BACK)
    assert v.showing_game()
    playing[0] = False
    v.handle_nav(NavAction.BACK)
    assert not v.showing_game()


def test_finished_game_can_replay_its_platinum(qtbot):
    asked = []
    v = GamesView(FakeIcons(), FakeCovers(), replay=asked.append)
    qtbot.addWidget(v)
    v.set_data(*library())
    v.open_game(3)
    v.panel._replay_button.click()
    assert (asked[0].appid, asked[0].game, len(asked[0].rows)) == (3, "Completo", 2)
