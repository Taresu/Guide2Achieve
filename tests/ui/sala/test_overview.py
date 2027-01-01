from PySide6.QtCore import Qt

from guide2achieve.ui.gamepad import NavAction
from guide2achieve.ui.sala.overview import OverviewView
from tests.helpers import FakeIcons
from tests.ui.sala.helpers import library


class FakeCovers:
    def path_for(self, appid, _icon=""):
        return None


def test_overview_see_all_signal(qtbot):
    v = OverviewView(FakeIcons(), FakeCovers())
    qtbot.addWidget(v)
    v.set_data(("Fire", None), *library())
    with qtbot.waitSignal(v.see_all) as sig:
        v.section("reach").link.linkActivated.emit("reach")
    assert sig.args == ["reach"]


def test_level_block_never_overlaps_counts(qtbot):
    from guide2achieve.ui.sala.overview import _Header

    h = _Header()
    qtbot.addWidget(h)
    v = OverviewView(FakeIcons(), FakeCovers())
    v.set_data(("Fire", None), *library())
    h.stats, h.name = v._header.stats, "Fire"
    h.resize(560, 96)
    assert h.level_left() >= h.counts_right() + 16


def test_avatar_url_is_loaded_and_drawn(qtbot, tmp_path):
    from PySide6.QtGui import QColor, QPixmap

    img = tmp_path / "a.png"
    pm = QPixmap(8, 8)
    pm.fill(QColor("red"))
    pm.save(str(img))

    class Avatars:
        def path_for(self, _appid, url):
            return img if url == "https://avatars.steamstatic.com/x_full.jpg" else None

    v = OverviewView(FakeIcons(), FakeCovers(), Avatars())
    qtbot.addWidget(v)
    v.set_data(("Fire", "https://avatars.steamstatic.com/x_full.jpg"), *library())
    qtbot.waitUntil(lambda: v._header.avatar is not None, timeout=2000)


def texts(v, key):
    return [c.texts() for c in v.section(key).cards()]


def make(qtbot, size=(1100, 700)):
    v = OverviewView(FakeIcons(), FakeCovers())
    qtbot.addWidget(v)
    v.resize(*size)
    v.set_data(("Fire", None), *library())
    v.show()
    return v


def test_overview_sections(qtbot):
    v = make(qtbot)
    assert "Fire" in v.header_text() and "Level" in v.header_text() and "Games in progress: 2" in v.header_text()
    assert texts(v, "continue")[0][:3] == ["Started", "3 to go", "1/4 · 25%"]        # unlocked something last
    assert texts(v, "reach")[0][:4] == ["Almost", "1 to go", "3/4 · 75%", "Hardest: 4.0%"]
    assert [t[0] for t in texts(v, "recent")] == [f"Nome {x}" for x in "jiecba"]
    assert texts(v, "rarest")[0] == ["Nome i", "Completo", "0.5%"]
    v.grab()


def test_empty_sections_are_hidden(qtbot):
    v = OverviewView(FakeIcons(), FakeCovers())
    qtbot.addWidget(v)
    v.set_data(("Fire", None), [], [])
    v.show()
    assert not any(v.section(k).isVisible() for k in ("continue", "reach", "recent", "rarest"))
    v.handle_nav(NavAction.DOWN)
    assert v.selected_card() is None


def test_cards_never_leave_the_page_at_any_width(qtbot):
    v = make(qtbot)
    for width in (690, 1000, 1300, 1700):
        v.resize(width, 700)
        qtbot.wait(20)
        for key in ("continue", "reach", "recent", "rarest"):
            s = v.section(key)
            assert all(c.geometry().right() < s.width() for c in s.cards()), (width, key)
            assert len({c.size().toTuple() for c in s.cards()}) == 1
        v.grab()
    assert v.section("recent").columns() == 3


def test_click_arrows_and_controller_open_games(qtbot):
    v = make(qtbot)
    opened = []
    v.open_game.connect(opened.append)
    qtbot.mouseClick(v.section("reach").cards()[0], Qt.LeftButton)
    assert opened == [1]
    v.handle_nav(NavAction.DOWN)
    assert v.selected_card() is v.section("continue").cards()[0]
    v.handle_nav(NavAction.DOWN)
    v.handle_nav(NavAction.RIGHT)
    assert v.selected_card() is v.section("reach").cards()[1]
    v.set_data(("Fire", None), *library())                    # a refresh keeps the selection
    v.handle_nav(NavAction.CONFIRM)
    assert opened == [1, 2]


def test_secret_goal_stays_concealed(qtbot):
    from dataclasses import replace

    games, achs = library()
    achs = [replace(a, hidden=a.unlocked_at is None) for a in achs]
    v = OverviewView(FakeIcons(), FakeCovers())
    qtbot.addWidget(v)
    v.set_data(("Fire", None), games, achs)
    card = v.section("continue").cards()[0]
    assert "Nome f" not in card.texts() and "desc f" not in card.accessibleName()
    v.set_reveal_all(True)
    assert "Nome f" in card.texts() and "Nome f" in card.accessibleName()


def test_counts_are_buttons_for_mouse_and_controller(qtbot):
    from guide2achieve.core.tiers import Tier

    v, asked = make(qtbot), []
    v.see_tier.connect(asked.append)
    chips = {c.tier: c for c in v.count_chips()}
    assert [c.tier for c in v.count_chips()] == [Tier.PLATINUM, Tier.GOLD, Tier.SILVER, Tier.BRONZE]
    assert all(a.geometry().right() < b.geometry().left() for a, b in zip(v.count_chips(), v.count_chips()[1:]))
    qtbot.mouseClick(chips[Tier.BRONZE], Qt.LeftButton)
    assert asked == [Tier.BRONZE]
    v.handle_nav(NavAction.DOWN)
    assert v.selected_card() is v.section("continue").cards()[0]  # the arrows still start at the game
    v.handle_nav(NavAction.UP)
    assert v.selected_card() in v.count_chips()
    v.handle_nav(NavAction.CONFIRM)
    assert len(asked) == 2
