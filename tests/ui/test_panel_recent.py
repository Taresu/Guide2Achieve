from guide2achieve.app.panel_data import PanelData
from guide2achieve.app.seen_unlocks import SeenUnlocks
from guide2achieve.core.panel_model import build_rows
from guide2achieve.ui.panel import PanelWindow
from tests.helpers import FakeIcons, d

DEFS = [d(f"A{n}", n, f"Ach {n}") for n in range(30)]
PCT = {f"A{n}": 90.0 - n for n in range(30)}


def game(unlocks):
    return PanelData(10, "G", build_rows(DEFS, {(1, n): ts for n, ts in unlocks.items()}, PCT, "english"), True)


def panel(qtbot, seen=None):
    w = PanelWindow(FakeIcons(), seen=seen)
    qtbot.addWidget(w)
    return w


def new(w):
    return {i.row.api_name for i in w.items() if i.new}


def recent(w):
    return [i.row.api_name for i in w.items() if i.recent and i.row]


def test_new_mark_lasts_until_the_next_opening(qtbot):
    seen = SeenUnlocks()
    w = panel(qtbot, seen)
    w.show_data(game({0: 10}))
    assert recent(w) == ["A0"] and new(w) == set()          # first time: nothing to compare with
    w.show_data(game({0: 10, 5: 20}))
    assert recent(w) == ["A5", "A0"] and new(w) == {"A5"}
    w.grab()
    w.show_data(game({0: 10, 5: 20}))
    assert new(w) == set()


def test_live_unlock_is_new_and_counts_as_seen_only_if_visible(qtbot):
    seen = SeenUnlocks()
    w = panel(qtbot, seen)
    w.show_data(game({0: 10}))
    w.update_data(game({0: 10, 1: 20}))                     # hidden: the player hasn't seen it
    assert new(w) == {"A1"} and seen.last(10) == 10
    w.show_passive()
    w.update_data(game({0: 10, 1: 20, 2: 30}))
    assert new(w) == {"A1", "A2"} and seen.last(10) == 30


def test_live_unlock_shows_at_top_without_moving_the_reader(qtbot):
    w = panel(qtbot)
    w.show_data(game({0: 10}))
    w.show_passive()
    qtbot.wait(50)
    bar = w._list.verticalScrollBar()
    w.update_data(game({0: 10, 1: 20}))
    assert bar.value() == 0 and recent(w) == ["A1", "A0"]   # at the top: it appears there
    bar.setValue(700)                                       # scrolled with the mouse, selection still at the top
    top = w._list.indexAt(w._list.viewport().rect().topLeft())
    before = (w.items()[top.row()].row.api_name, w._list.visualRect(top).top())
    w.update_data(game({0: 10, 1: 20, 2: 30}))
    top = w._list.indexAt(w._list.viewport().rect().topLeft())
    assert (w.items()[top.row()].row.api_name, w._list.visualRect(top).top()) == before


def test_selection_follows_a_row_that_leaves_recent(qtbot):
    w = panel(qtbot)
    w.show_data(game({0: 10, 1: 20, 2: 30}))
    w._index = 3
    assert w.items()[3].recent and w.items()[3].row.api_name == "A0"
    w.update_data(game({0: 10, 1: 20, 2: 30, 3: 40}))
    it = w.items()[w.current_index()]
    assert it.row.api_name == "A0" and not it.recent


def test_recent_section_collapses(qtbot):
    w = panel(qtbot)
    w.show_data(game({0: 10}))
    w._index = 0
    w._confirm()
    assert w.items()[0].recent and w.items()[0].collapsed and recent(w) == []
