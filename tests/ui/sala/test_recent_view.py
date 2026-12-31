from guide2achieve.ui.gamepad import NavAction
from guide2achieve.ui.sala.recent_view import RecentView
from tests.helpers import FakeIcons
from tests.ui.sala.helpers import library


def test_recent_lists_unlocks_of_all_games_newest_first(qtbot):
    v = RecentView(FakeIcons())
    qtbot.addWidget(v)
    v.set_rows(library()[1])
    names = lambda: [a.api_name for a in v._model.rows()]
    assert names() == ["j", "i", "e", "c", "b", "a"]
    for action in (NavAction.LEFT, NavAction.RIGHT, NavAction.SORT, NavAction.REVEAL_ALL):
        v.handle_nav(action)                              # the page stays on unlocked, by date
    assert names() == ["j", "i", "e", "c", "b", "a"] and v.mode == "list"
    v.resize(1000, 600)
    v.grab()
    opened = []
    v.open_game.connect(opened.append)
    v.handle_nav(NavAction.DOWN)
    v.handle_nav(NavAction.CONFIRM)
    assert opened == [3]
