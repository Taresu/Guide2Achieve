import pytest
from PySide6.QtCore import QRect
from PySide6.QtCore import Qt

from guide2achieve.core.presenter import TrophyNotification
from guide2achieve.core.reveal import BEATS
from guide2achieve.core.tiers import Tier
from guide2achieve.ui.text_paint import rarity_color
from guide2achieve.ui.overlay_base import fit_scale
from guide2achieve.ui.toast import CROWDED, TrophyToast


@pytest.fixture
def make(qtbot):
    def build(title="T", icon=None, tier=Tier.GOLD, speed=1.0):
        w = TrophyToast(TrophyNotification("trophy", title, "", "Gold · Rare · 12%", tier, icon), speed=speed)
        qtbot.addWidget(w)
        return w
    return build


def pixels(w, t):
    w.seek(t)
    return w.grab().toImage()


def test_box_keeps_right_edge_and_opens_left(make):
    w, b = make(), BEATS[Tier.GOLD]
    w.seek(b.open + 0.1)
    partial = w.box_rect()
    w.seek(b.hit)
    full = w.box_rect()
    assert partial.right() == pytest.approx(full.right()) == pytest.approx(w.width() - 24 * w.scale, abs=0.5)
    assert full.left() < partial.left()


def test_long_title_stays_inside(make):
    w = make(title="W" * 300)
    w.seek(BEATS[Tier.GOLD].hit)
    assert w.box_rect().left() >= 24
    assert all(w.box_rect().contains(r) for r in w.text_rects())


def test_broken_icon_keeps_the_trophy(make, tmp_path):
    bad = tmp_path / "x.png"
    bad.write_bytes(b"nope")
    assert pixels(make(icon=bad), 3.0) == pixels(make(icon=None), 3.0)


def test_stall_jumps_to_the_right_moment(qtbot, make, monkeypatch):
    w = make()
    monkeypatch.setattr(w, "elapsed", lambda: 99.0)
    with qtbot.waitSignal(w.finished, timeout=500):
        w._tick()


def test_timer_stops_when_finished(qtbot, make):
    w = make(speed=50)
    with qtbot.waitSignal(w.finished, timeout=2000):
        w.start()
    assert not w._timer.isActive()


@pytest.mark.parametrize("tier", (Tier.BRONZE, Tier.SILVER, Tier.GOLD))
def test_each_tier_has_its_own_entrance(make, monkeypatch, tier):
    t = 1.5 if tier is Tier.GOLD else BEATS[tier].open / 2  # gold's starts with its explosion
    full = pixels(make(tier=tier), t)
    for part in ("_paint_entrance", "_paint_polish"):
        monkeypatch.setattr(TrophyToast, part, lambda *a: None)
    assert full != pixels(make(tier=tier), t)


def test_silver_sheen_stays_on_the_metal(make, monkeypatch):
    t = BEATS[Tier.SILVER].open / 2
    full = pixels(make(tier=Tier.SILVER), t)
    for part in ("_paint_entrance", "_paint_polish"):
        monkeypatch.setattr(TrophyToast, part, lambda *a: None)
    plain = pixels(make(tier=Tier.SILVER), t)
    changed = [(x, y) for x in range(full.width()) for y in range(full.height()) if full.pixel(x, y) != plain.pixel(x, y)]
    assert changed and all(plain.pixelColor(x, y).alpha() > 0 for x, y in changed)


def test_impact_is_announced_once_even_after_a_stall(make, monkeypatch):
    w, hits = make(), []
    w.impact.connect(lambda: hits.append(w.t))
    for t in (0.5, 1.0, 2.0, 2.1):
        monkeypatch.setattr(w, "elapsed", lambda t=t: t)
        w._tick()
    assert len(hits) == 1


def test_edge_light_closes_with_the_toast(qtbot, make):
    w = make(speed=20)
    light = w.light
    assert light is not None and light.windowFlags() & Qt.WindowTransparentForInput
    with qtbot.waitSignal(w.finished, timeout=2000):
        w.start()
    assert not light.isVisible()


def test_bronze_has_no_edge_light(make):
    assert make(tier=Tier.BRONZE).light is None


@pytest.mark.parametrize("tier", (Tier.BRONZE, Tier.SILVER, Tier.GOLD))
def test_small_trophy_sits_beside_the_title(make, tier):
    w = make(tier=tier)
    title, detail = w.text_rects()
    mark = w.mark_rect()
    assert mark.right() < title.left() and abs(mark.center().y() - title.center().y()) <= 1
    assert mark.left() == detail.left()  # both lines start together
    img, ratio = pixels(w, BEATS[tier].hit + 1), w.devicePixelRatio()
    at = (mark.center() * ratio).toPoint()
    assert img.pixelColor(at).lightness() > 60  # metal, not the dark card


def test_only_the_open_card_takes_clicks(qtbot, make, monkeypatch):
    w, b = make(), BEATS[Tier.GOLD]
    w.accept_clicks()
    monkeypatch.setattr(w, "elapsed", lambda: 0.0)
    w.start()
    seen = []
    for t in (b.open, b.hit, b.close - 0.1, b.close):
        w.seek(t)
        seen.append(w.click_area.isVisible())
    assert seen == [False, True, True, False]
    w.seek(b.hit)
    card = w.box_rect().toRect().translated(w.pos())
    assert w.click_area.geometry() == card  # not the light around it
    assert not w.click_area.windowFlags() & Qt.WindowTransparentForInput
    assert w.click_area.windowFlags() & Qt.WindowDoesNotAcceptFocus


def test_click_is_announced_and_closes_the_notification(qtbot, make):
    w, clicks = make(), []
    w.accept_clicks()
    w.clicked.connect(lambda: clicks.append(1))
    w.start()
    w.seek(BEATS[Tier.GOLD].hit)
    area = w.click_area
    with qtbot.waitSignal(w.finished, timeout=500):
        qtbot.mouseClick(area, Qt.LeftButton)
    assert clicks == [1] and not area.isVisible()


def test_without_clicks_there_is_no_area(make):
    assert make().click_area is None


@pytest.mark.parametrize("percent", (0.8, 12.4, 62.0))
def test_bar_shows_how_many_players_have_it_in_the_rarity_color(qtbot, percent):
    w = TrophyToast(TrophyNotification("trophy", "T", "", "Rare · 12%", Tier.GOLD, None, percent=percent))
    qtbot.addWidget(w)
    img, ratio, bar = pixels(w, BEATS[Tier.GOLD].hit + 2), w.devicePixelRatio(), w.bar_rect()
    assert w.box_rect().contains(bar) and bar.top() >= w.text_rects()[1].bottom()
    y = round(bar.center().y() * ratio)

    def near(x, color):
        c = img.pixelColor(round(x * ratio), y)
        return max(abs(c.red() - color.red()), abs(c.green() - color.green()), abs(c.blue() - color.blue())) < 30
    color, filled = rarity_color(percent), max(bar.height(), bar.width() * percent / 100)
    assert near(bar.left() + filled / 2, color)
    assert not near(bar.left() + filled + 4, color)


def test_no_bar_when_the_rarity_is_unknown(make):
    assert make().bar_rect() is None


def test_card_leaves_early_when_others_wait(make, monkeypatch):
    w, b = make(), BEATS[Tier.GOLD]
    now = [b.hit + 1]
    monkeypatch.setattr(w, "elapsed", lambda: now[0])
    w.crowded = True
    w._tick()
    assert w.t == b.hit + 1  # still gets its time
    now[0] = b.hit + CROWDED
    w._tick()
    assert w.t == b.close
    now[0] += 0.5
    w._tick()
    assert w.t == pytest.approx(b.close + 0.5)  # and then goes on normally


@pytest.mark.parametrize("opens", (True, False))
def test_x_closes_without_opening(qtbot, make, opens):
    w, clicks = make(), []
    w.accept_clicks(opens)
    w.clicked.connect(lambda: clicks.append(1))
    w.start()
    w.seek(BEATS[Tier.GOLD].hit)
    zone = w.close_zone()
    assert zone.width() >= 32 and zone.height() >= 32  # easy to hit with a finger
    at = zone.center().toPoint() + w.pos() - w.click_area.pos()
    area, now = w.click_area, w.elapsed()
    qtbot.mouseClick(area, Qt.LeftButton, pos=at)
    assert clicks == [] and w.isVisible() and not area.isVisible()
    assert w.t == pytest.approx(BEATS[Tier.GOLD].close, abs=0.1)  # the ending plays from its start
    with qtbot.waitSignal(w.finished, timeout=4000):
        pass
    left = BEATS[Tier.GOLD].end - BEATS[Tier.GOLD].close
    assert w.elapsed() - now == pytest.approx(left, abs=0.4)


def test_x_during_the_ending_does_not_restart_it(make, monkeypatch):
    w, b = make(), BEATS[Tier.GOLD]
    now = [b.close + 1]
    monkeypatch.setattr(w, "elapsed", lambda: now[0])
    w.leave()
    w._tick()
    assert w.t == b.close + 1


def test_with_nothing_to_open_only_the_x_takes_clicks(make):
    w = make()
    w.accept_clicks(False)
    w.start()
    w.seek(BEATS[Tier.GOLD].hit)
    assert w.click_area.geometry() == w.close_zone().toRect().translated(w.pos())


def test_x_shows_only_when_it_works_and_never_over_the_title(make):
    t, plain, w = BEATS[Tier.GOLD].hit + 2, make(title="W" * 300), make(title="W" * 300)
    w.accept_clicks()
    assert pixels(w, t) != pixels(plain, t)
    assert not w.text_rects()[0].intersects(w.close_mark())
    assert w.box_rect().contains(w.close_zone())


def test_returns_to_the_top_while_on_screen(make, monkeypatch):
    """Another window can go over it at any moment: the trophy comes back, with its light behind and the clicks in front."""
    w, order, now = make(), [], [0.0]
    w.accept_clicks()
    monkeypatch.setattr(w, "elapsed", lambda: now[0])
    w.start()
    for name, part in (("light", w.light), ("card", w), ("clicks", w.click_area)):
        monkeypatch.setattr(part, "raise_", lambda name=name: order.append(name))
    for moment, expected in ((BEATS[Tier.GOLD].beat + 0.1, ["light", "card"]), (BEATS[Tier.GOLD].hit, ["card", "clicks"])):
        now[0] = moment
        w._tick()
        order.clear()
        for _ in range(36):  # about 0.6 s
            w._tick()
        assert order == expected * 3


@pytest.mark.parametrize("screen, card, platinum", (
    ((1920, 1080), 1.4, 1.25), ((3840, 2160), 2.8, 2.5),  # the same share of a bigger screen
    ((1280, 800), 1.4, 800 / 680), ((400, 300), 0.9 * 400 / 488, 300 / 680)))  # never past the edges
def test_size_follows_the_screen(screen, card, platinum):
    assert fit_scale(1.4, 488, 168, *screen, share=0.9) == pytest.approx(card)
    assert fit_scale(1.25, 760, 680, *screen) == pytest.approx(platinum)


def test_card_is_bigger_and_everything_on_it_grows_together(qtbot, monkeypatch):
    monkeypatch.setattr(TrophyToast, "_geo", lambda self: QRect(0, 0, 1920, 1080))
    w = TrophyToast(TrophyNotification("trophy", "T", "", "Common", Tier.GOLD, None, percent=60.0))
    qtbot.addWidget(w)
    w.seek(5.0)
    assert w.scale == 1.4 and w.box_rect().height() == pytest.approx(72 * 1.4)
    for r in (*w.text_rects(), w.bar_rect(), w.close_zone(), w.mark_rect()):
        assert w.box_rect().adjusted(-0.01, -0.01, 0.01, 0.01).contains(r)
