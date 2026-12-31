import pytest
from PySide6.QtCore import Qt

from guide2achieve import strings
from guide2achieve.app.compare import CompareFeed
from guide2achieve.ui.gamepad import NavAction
from guide2achieve.ui.sala.compare_view import CompareView, _columns
from tests.app.test_compare import ANA, ME, Api, Rarity
from tests.helpers import FakeIcons
from tests.ui.sala.helpers import library
from tests.ui.sala.test_window import FakeCovers


@pytest.fixture
def view(qtbot):
    opened = []
    games, achs = library()
    v = CompareView(FakeIcons(), FakeCovers(), None,
                    lambda t: CompareFeed(Api(), t, ME, achs, Rarity(), sleep=lambda s: None), opened.append)
    qtbot.addWidget(v)
    v.opened = opened
    v.resize(1200, 900)
    v.set_library("Fire", "", games, achs)
    v.show()
    return v


def ready(qtbot, v):
    v.compare(("id", ANA))
    qtbot.waitUntil(lambda: v.board.data is not None and not v.board.data.loading, timeout=3000)


def texts(v, key):
    return [c.texts() for c in v.board.section(key).cards()]


def test_starts_by_asking_for_someone(qtbot, view):
    assert texts(view, "pick") and not view.is_reading()
    with qtbot.waitSignal(view.pick_friend):
        view.handle_nav(NavAction.DOWN)
        view.handle_nav(NavAction.CONFIRM)


def test_totals_common_games_and_rarest(qtbot, view):
    ready(qtbot, view)
    b = view.board
    assert b.message.text() == "You and Ana · 3 games in common"
    assert [(name, n[1], n[5]) for name, _a, n in b.versus.rows] == [("Fire", 1, 6), ("Ana", 0, 3)]
    common = {t[0]: t[1:] for t in texts(view, "common")}
    assert common["Almost"] == ["You: 3/4 · 75%", "Ana: 2/4 · 50%"]
    assert common["Started"][1] == "Ana: not visible" and common["Completo"][1] == "Ana: 0/2 · 0%"
    assert texts(view, "theirs") == [["Nome d", "Almost", strings.CMP_YOU_LACK, "4.0%"],
                                     ["Nome a", "Almost", strings.CMP_BOTH_HAVE, "90.0%"]]
    view.handle_nav(NavAction.SORT)                                     # any game
    first = texts(view, "theirs")[0]
    assert first == [strings.SECRET_NAME, "Other", strings.CMP_YOU_LACK, "0.4%"]   # hidden one stays secret
    view.set_reveal_all(True)
    assert texts(view, "theirs")[0][0] == "Very Rare"
    b.grab()


def test_one_game_side_by_side(qtbot, view):
    ready(qtbot, view)
    card = next(c for c in view.board.section("common").cards() if c.appid() == 1)
    qtbot.mouseClick(card, Qt.LeftButton)
    g = view.game
    names = lambda: [x.ach.api_name for x in g.model.rows]  # noqa: E731
    assert view.showing_game() and names() == ["a", "b", "c", "d"]
    view.handle_nav(NavAction.RIGHT)
    assert names() == ["d"]                                             # only Ana
    view.handle_nav(NavAction.RIGHT)
    assert names() == ["b", "c"]                                        # only you
    view.handle_nav(NavAction.REVERSE)
    assert names() == ["c", "b"]
    view.grab()
    with qtbot.waitSignal(view.open_game) as s:
        view.handle_nav(NavAction.CONFIRM)
    assert s.args == [1]
    assert view.handle_nav(NavAction.BACK) and not view.showing_game()


def test_other_games_open_the_store_and_the_profile_opens(qtbot, view):
    ready(qtbot, view)
    view.handle_nav(NavAction.SORT)
    view.board.section("theirs").cards()[0].activate()
    view.handle_nav(NavAction.REVEAL_ALL)
    assert view.opened == ["https://store.steampowered.com/app/99", f"https://steamcommunity.com/profiles/{ANA}"]


def test_typed_profile_and_messages(qtbot, view):
    view.board.field.setText("not a profile!")
    qtbot.keyClick(view.board.field, Qt.Key_Return)
    assert view.board.message.text() == strings.CMP_BAD_INPUT
    for typed, message in (("nobody", strings.CMP_NOT_FOUND), ("me", strings.CMP_SELF)):
        view.board.field.setText(typed)
        qtbot.mouseClick(view.board.button, Qt.LeftButton)
        qtbot.waitUntil(lambda m=message: view.board.message.text() == m, timeout=3000)
    view._make_feed = lambda t: None
    view.compare(("id", ANA))
    assert view.board.message.text() == strings.CMP_NO_KEY


def test_reads_only_while_visible(qtbot, view):
    view.hide()
    view.compare(("id", ANA))
    assert not view.is_reading()
    view.show()
    assert view.is_reading()
    view.hide()
    assert not view.is_reading()


def test_columns_never_overlap():
    for width in (640, 899, 900, 1600):
        spans = sorted(_columns(width).values())
        assert all(x + w < nx for (x, w), (nx, _w) in zip(spans, spans[1:])) and spans[0][1] > 200
