import pytest
from PySide6.QtCore import Qt

from guide2achieve.core.presenter import TrophyNotification
from guide2achieve.core.reveal import BEATS
from guide2achieve.core.tiers import Tier
from guide2achieve.ui.toast import TrophyToast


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
    assert partial.right() == full.right() == w.width() - 24
    assert full.left() < partial.left()


def test_long_title_stays_inside(make):
    w = make(title="W" * 300)
    w.seek(2.0)
    assert w.box_rect().left() >= 24
    assert all(w.box_rect().contains(r) for r in w.text_rects())


def test_broken_icon_keeps_the_trophy(make, tmp_path):
    bad = tmp_path / "x.png"
    bad.write_bytes(b"nope")
    assert pixels(make(icon=bad), 2.0) == pixels(make(icon=None), 2.0)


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
    t = BEATS[tier].open / 2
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


def test_each_moment_is_announced_once_even_after_a_stall(make, monkeypatch):
    w, heard, b = make(), [], BEATS[Tier.GOLD]
    w.moment.connect(heard.append)
    for t in (b.open, b.hit + 0.1, b.hit + 0.2, b.burst - 0.5, b.burst):
        monkeypatch.setattr(w, "elapsed", lambda t=t: t)
        w._tick()
    assert heard == ["burst"]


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


def test_everything_moves_with_the_shake(make, monkeypatch):
    w, t = make(), BEATS[Tier.GOLD].burst + 0.3
    monkeypatch.setattr("guide2achieve.ui.toast.shake", lambda tier, t: (0, 0))
    still = pixels(w, t)
    monkeypatch.setattr("guide2achieve.ui.toast.shake", lambda tier, t: (-8, 4))
    assert pixels(w, t) != still


def test_the_side_light_shakes_without_leaving_the_edge_dark(make):
    light = make().light
    light.set_strength(1.0)
    still = light.grab().toImage()
    light.set_strength(1.0, (-18, 14))
    moved = light.grab().toImage()
    assert moved != still
    assert moved.pixelColor(moved.width() - 1, 0).alpha() > 0 or moved.pixelColor(moved.width() - 1, 0).lightness() > 0
