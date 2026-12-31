import logging

from PySide6.QtCore import Qt

from guide2achieve.core.presenter import TrophyNotification
from guide2achieve.core.tiers import Tier
from guide2achieve.ui.overlay import NotificationQueue, PlatinumBanner, TrophyToast


def n(kind="trophy", tier=Tier.GOLD):
    return TrophyNotification(kind, "T", "You earned a trophy", "Gold", tier, None)


def _click_through(w):
    f = w.windowFlags()
    return (bool(f & Qt.WindowTransparentForInput) and bool(f & Qt.WindowStaysOnTopHint)
            and bool(f & Qt.WindowDoesNotAcceptFocus) and bool(f & Qt.FramelessWindowHint)
            and w.testAttribute(Qt.WA_TranslucentBackground)
            and w.testAttribute(Qt.WA_ShowWithoutActivating))


def test_toast_flags_click_through(qtbot):
    w = TrophyToast(n())
    qtbot.addWidget(w)
    assert _click_through(w)


def test_platinum_flags_click_through(qtbot):
    w = PlatinumBanner(n("platinum", Tier.PLATINUM))
    qtbot.addWidget(w)
    assert _click_through(w)


def test_toast_top_right_platinum_centered(qtbot):
    t = TrophyToast(n()); p = PlatinumBanner(n("platinum", Tier.PLATINUM))
    qtbot.addWidget(t); qtbot.addWidget(p)
    geo = t.screen().availableGeometry()
    tx, ty = t.target_pos().x(), t.target_pos().y()
    assert tx + t.width() == geo.right() + 1 - 24 and ty == geo.top() + 24
    assert abs(p.target_pos().x() + p.width() / 2 - geo.center().x()) <= 1


def test_queue_shows_one_at_a_time(qtbot):
    q = NotificationQueue(None, toast_ms=50, platinum_ms=80)
    q.enqueue(n()); q.enqueue(n()); q.enqueue(n("platinum", Tier.PLATINUM))
    assert q.current is not None and q.pending() == 2
    qtbot.waitUntil(lambda: q.pending() == 0 and q.current is None, timeout=3000)


def test_queue_plays_sound_per_kind(qtbot):
    played = []
    snd = type("S", (), {"play": lambda self, k: played.append(k)})()
    q = NotificationQueue(snd, toast_ms=30, platinum_ms=30)
    q.enqueue(n()); q.enqueue(n("platinum", Tier.PLATINUM))
    qtbot.waitUntil(lambda: played == ["trophy", "platinum"], timeout=2000)


def test_toast_grows_for_description(qtbot):
    with_desc = TrophyToast(TrophyNotification("trophy", "T", "You earned a trophy", "Gold", Tier.GOLD, None,
                                               "Bake 100 billion cookies in one ascension."))
    without = TrophyToast(n())
    qtbot.addWidget(with_desc); qtbot.addWidget(without)
    assert with_desc.height() > without.height()
    with_desc.grab()  # paints without error


def test_queue_logs_shown_and_painted(qtbot, caplog):
    caplog.set_level(logging.INFO, logger="guide2achieve")
    q = NotificationQueue(None, toast_ms=200)
    q.enqueue(n())
    qtbot.waitUntil(lambda: q.current is None, timeout=3000)
    assert "shown: trophy" in caplog.text
    assert "closed: trophy" in caplog.text and "painted=True" in caplog.text
