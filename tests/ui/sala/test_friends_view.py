import time

import pytest
from PySide6.QtCore import Qt

from guide2achieve import strings
from guide2achieve.app.friends import Friend, FriendGame, FriendsData
from guide2achieve.ui.gamepad import NavAction
from guide2achieve.ui.sala.friends_view import FriendsView, minutes_text
from tests.helpers import FakeIcons
from tests.ui.sala.helpers import game
from tests.ui.sala.test_window import FakeCovers


def data(loading=False):
    hades, hue = FriendGame(10, "Hades", 90, 1, 4), FriendGame(20, "Hue", 600, 2, 2)
    now = time.time()
    return FriendsData((
        Friend("1", "Ana", "", True, 0, hades, now - 40 * 60 - 5, False, (hue, hades), True),
        Friend("2", "Bia", "", True, 0, games=(), loaded=True, private=True),
        Friend("3", "Caio", "", False, int(now) - 7200, games=(hades,), loaded=True)), loading)


@pytest.fixture
def view(qtbot):
    opened = []
    v = FriendsView(FakeIcons(), FakeCovers(), None, lambda: None, opened.append)
    qtbot.addWidget(v)
    v.opened = opened
    v.resize(1200, 800)
    v.show()
    v.set_library([game(10, 4, 3, "Hades")])
    v.set_data(data())
    return v


def texts(v, key):
    return [c.texts() for c in v.section(key).cards()]


def test_shows_who_plays_for_how_long_and_both_progresses(view):
    assert texts(view, "playing") == [["Ana", "for at least 40 min", "Hades", "1/4 · 25%", "You: 3/4 · 75%"]]
    assert strings.FR_PRIVATE in texts(view, "online")[0]
    caio = texts(view, "offline")[0]
    assert caio[:2] == ["Caio", "Last online 2 h ago"] and caio[-3:] == ["Hades", "1 h 30 min", "1/4"]
    assert texts(view, "popular") == [["Hades", "2 friends · 3 h", "You: 3/4 · 75%"],
                                      ["Hue", "1 friend · 10 h", "Not in your library"]]
    assert view.message() == "3 friends · 2 online · 1 playing"
    view.grab()


def test_opens_compare_library_or_store(qtbot, view):
    with qtbot.waitSignal(view.compare) as s:
        qtbot.mouseClick(view.section("playing").cards()[0], Qt.LeftButton)
    assert s.args == ["1"]
    with qtbot.waitSignal(view.open_game) as s:
        qtbot.mouseClick(view.section("popular").cards()[0], Qt.LeftButton)
    assert s.args == [10]
    qtbot.mouseClick(view.section("popular").cards()[1], Qt.LeftButton)
    assert view.opened == ["https://store.steampowered.com/app/20"]


def test_highlight_follows_the_friend_when_the_list_changes(view):
    for _ in range(2):
        view.handle_nav(NavAction.DOWN)
    assert view.selected_card().key() == "2" and view.nav_hints()[1][1] == strings.NAV_COMPARE
    d = data()
    ana, bia, caio = d.friends
    view.set_data(FriendsData((ana, Friend("0", "Zoe", "", True, 0), bia, caio), False))
    assert view.selected_card().key() == "2"
    view.set_data(FriendsData((ana, caio), False))
    assert view.selected_card() is None


def test_reads_steam_only_while_visible(qtbot, monkeypatch):
    class Feed:
        live = True

        def poll_due(self):
            return False

        def details(self):
            return iter(())

        def snapshot(self, loading=False):
            return data(loading)

    v = FriendsView(FakeIcons(), FakeCovers(), None, Feed)
    qtbot.addWidget(v)
    assert not v.is_reading()
    v.show()
    assert v.is_reading()
    qtbot.waitUntil(lambda: "3 friends" in v.message(), timeout=3000)
    v.hide()
    assert not v.is_reading()


def test_without_key_and_private_list_say_what_to_do(view):
    view.start()
    assert view.message() == strings.FR_NO_KEY
    view._on_failed("friends_private")
    assert view.message() == strings.FR_LIST_PRIVATE


def test_minutes_text():
    assert [minutes_text(m) for m in (5, 60, 80, 725)] == ["5 min", "1 h", "1 h 20 min", "12 h"]


def test_spacewar_gets_its_own_cover_and_explanation(qtbot, view):
    war = FriendGame(480, "Spacewar", 90, 0, 5)
    view.set_data(FriendsData((Friend("1", "Ana", "", True, 0, war, time.time(), False, (war,), True),), False))
    assert texts(view, "playing")[0][-1] == strings.SPACEWAR_NOTE
    card = view.section("popular").cards()[0]
    img = card.grab().toImage()
    assert len({img.pixelColor(x, y).name() for x in range(10, card.width() - 10, 2) for y in range(10, 90, 2)}) > 10
    assert card.action() == strings.NAV_SPACEWAR
    qtbot.mouseClick(card, Qt.LeftButton)
    assert view.opened == ["https://partner.steamgames.com/doc/sdk/api/example"]


def test_spacewar_has_a_small_icon_in_the_friend_row(view):
    war = FriendGame(480, "Spacewar", 90, 0, 5)
    view.set_data(FriendsData((Friend("1", "Ana", "", True, 0, None, games=(FriendGame(1, "Other", 95, 1, 2), war), loaded=True),), False))
    img = view.section("online").cards()[0].grab().toImage()
    pixels = [img.pixelColor(x, y) for x in range(12, 32) for y in range(85, 105)]
    assert any(c.green() > 200 and c.red() < 180 for c in pixels)       # the green ship
    assert sum(c.lightness() < 40 for c in pixels) > len(pixels) / 2     # on a dark sky, whatever was drawn before
