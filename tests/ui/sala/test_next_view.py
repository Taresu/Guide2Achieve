from guide2achieve.ui.gamepad import NavAction
from guide2achieve.ui.sala.next_view import NextView
from tests.helpers import FakeIcons
from tests.ui.sala.helpers import library


class FakeCovers:
    def path_for(self, appid, _icon=""):
        return None


def test_next_view_by_game_and_overall_toggle(qtbot):
    v = NextView(FakeIcons(), FakeCovers())
    qtbot.addWidget(v)
    v.set_data(*library(), hidden=set())
    assert v.mode == "game" and v.items_text() == ["Quase · Nome d", "Começado · Nome f"]
    v.handle_nav(NavAction.RIGHT)
    assert v.mode == "overall" and v.items_text()[0] == "Começado · Nome f"   # só jogos começados
    v.set_started_only(False)
    assert v.items_text()[0] == "Novo · Nome k"
    with qtbot.waitSignal(v.open_game) as sig:
        v.handle_nav(NavAction.CONFIRM)
    assert sig.args == [4]


def test_next_view_hide_game_emits_and_removes(qtbot):
    v = NextView(FakeIcons(), FakeCovers())
    qtbot.addWidget(v)
    v.set_data(*library(), hidden=set())
    with qtbot.waitSignal(v.hide_game) as sig:
        v.hide_game_at(0)
    assert sig.args == [1] and v.items_text() == ["Começado · Nome f"]
    v.grab()
