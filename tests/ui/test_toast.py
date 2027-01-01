import pytest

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
