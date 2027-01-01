import pytest
from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap

from guide2achieve.core.presenter import TrophyNotification
from guide2achieve.core.reveal import BEATS
from guide2achieve.core.tiers import Tier
from guide2achieve.ui.screen_border import DEPTH, ScreenBorder, inset
from guide2achieve.ui.toast import TrophyToast


@pytest.fixture
def make(qtbot):
    def build(title="T", icon=None, tier=Tier.GOLD, speed=1.0):
        w = TrophyToast(TrophyNotification("trophy", title, "", "Gold · Rare · 12%", tier, icon), speed=speed)
        qtbot.addWidget(w)
        return w
    return build


def without_entrance(monkeypatch):
    monkeypatch.setattr(TrophyToast, "_paint_entrance", lambda *a: None)
    monkeypatch.setattr(TrophyToast, "_polished", lambda self, metal, k: QPixmap())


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
    without_entrance(monkeypatch)
    assert full != pixels(make(tier=tier), t)


def test_silver_sheen_stays_on_the_metal(make, monkeypatch):
    t = BEATS[Tier.SILVER].open / 2
    full = pixels(make(tier=Tier.SILVER), t)
    without_entrance(monkeypatch)
    plain = pixels(make(tier=Tier.SILVER), t)
    changed = [(x, y) for x in range(full.width()) for y in range(full.height()) if full.pixel(x, y) != plain.pixel(x, y)]
    assert changed and all(plain.pixelColor(x, y).alpha() > 0 for x, y in changed)


def test_each_moment_is_announced_once_even_after_a_stall(make, monkeypatch):
    w, heard = make(), []
    w.moment.connect(heard.append)
    for t in (0.5, 1.2, 1.3, 4.9, 5.0):
        monkeypatch.setattr(w, "elapsed", lambda t=t: t)
        w._tick()
    assert heard == ["hit", "finale"]


@pytest.mark.parametrize("tier", (Tier.BRONZE, Tier.SILVER, Tier.GOLD))
def test_burst_throws_sparks_outside_the_card(make, tier):
    w, b = make(tier=tier), BEATS[tier]
    w.seek(b.burst - 0.01)
    card = w.box_rect()
    img = pixels(w, b.burst + 0.25)
    assert any(img.pixelColor(x, y).alpha() > 60 for x in range(int(card.left())) for y in range(img.height()))


def test_border_closes_with_the_toast(qtbot, make):
    w = make(speed=20)
    strips = w.border.strips
    with qtbot.waitSignal(w.finished, timeout=2000):
        w.start()
        assert all(s.isVisible() for s in strips)
    assert not any(s.isVisible() for s in strips)


def test_border_goes_around_the_screen_and_leaves_the_center(qtbot):
    screen = QRect(100, 50, 1000, 700)
    border = ScreenBorder(screen, QColor("red"))
    for s in border.strips:
        qtbot.addWidget(s)
        assert s.windowFlags() & Qt.WindowTransparentForInput
    areas = [s.geometry() for s in border.strips]
    assert not any(a.intersects(b) for i, a in enumerate(areas) for b in areas[i + 1:])
    assert all(any(a.contains(p) for a in areas) for p in
               (screen.topLeft(), screen.topRight(), screen.bottomLeft(), screen.bottomRight()))
    assert not any(a.intersects(screen.adjusted(120, 120, -120, -120)) for a in areas)


@pytest.mark.parametrize("tier", (Tier.BRONZE, Tier.SILVER, Tier.GOLD))
def test_fire_moves_above_the_card(make, tier):
    w = make(tier=tier)
    w.seek(2.0)
    top = int(w.box_rect().top())
    flames = [pixels(w, t).copy(0, 0, w.width(), top - 8) for t in (2.0, 2.1)]
    assert flames[0] != flames[1]
    assert any(flames[0].pixelColor(x, y).alpha() > 30 for x in range(0, w.width(), 2) for y in range(flames[0].height()))


def frame_image(border, size):
    img = QImage(size, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    for s in border.strips:
        s.render(p, s.pos(), renderFlags=s.RenderFlag.DrawChildren)
    p.end()
    return img


def test_border_is_a_square_frame_with_sharp_corners(qtbot):
    screen = QRect(0, 0, 800, 600)
    border = ScreenBorder(screen, QColor("red"))
    for s in border.strips:
        qtbot.addWidget(s)
    border.seek(1.0, 0.0, 0.0)
    img = frame_image(border, screen.size())
    light = lambda x, y: img.pixelColor(x, y).alpha()
    assert min(light(1, 1), light(400, 1), light(798, 300), light(1, 598)) > 200  # solid up to the corners
    assert light(8, 8) == pytest.approx(light(400, 8), abs=3)  # the sides meet, they don't pile up
    assert light(400, 300) == 0


def test_inner_frame_jumps_on_impact():
    assert inset(1.0, 0.0) < inset(1.0, 0.4) < inset(1.0, 1.0) < DEPTH


def test_border_moves_at_half_the_pace_of_the_card_but_always_goes_dark(qtbot):
    border = ScreenBorder(QRect(0, 0, 800, 600), QColor("red"))
    for s in border.strips:
        qtbot.addWidget(s)
    shown = []
    for strength, t in ((0.5, 1.0), (0.6, 1.016), (0.7, 1.033), (0.0, 1.04)):
        border.seek(strength, t, 0)
        shown.append(border.strips[0].strength)
    assert shown == [0.5, 0.5, 0.7, 0.0]
