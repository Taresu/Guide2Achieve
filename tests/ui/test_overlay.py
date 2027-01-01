import logging

import pytest
from PySide6.QtCore import Qt

from guide2achieve.core.presenter import TrophyNotification
from guide2achieve.core.tiers import Tier
from guide2achieve.ui.overlay import NotificationQueue
from guide2achieve.ui.platinum import PlatinumScene
from guide2achieve.ui.toast import TrophyToast


def n(kind="trophy", tier=Tier.GOLD):
    return TrophyNotification(kind, "T", "", "Gold", tier, None)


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
    w = PlatinumScene(n("platinum", Tier.PLATINUM), keyboard=False)
    qtbot.addWidget(w)
    assert _click_through(w)


def test_toast_top_right_platinum_centered(qtbot):
    t = TrophyToast(n()); p = PlatinumScene(n("platinum", Tier.PLATINUM), keyboard=False)
    qtbot.addWidget(t); qtbot.addWidget(p)
    geo = t.screen().availableGeometry()
    tx, ty = t.target_pos().x(), t.target_pos().y()
    assert tx + t.width() == geo.right() + 1 and ty == geo.top()  # the glow's margin is part of the window
    assert abs(p.target_pos().x() + p.width() / 2 - geo.center().x()) <= 1


def test_queue_shows_one_at_a_time(qtbot):
    q = NotificationQueue(None, speed=50, keyboard=False)
    q.enqueue(n()); q.enqueue(n()); q.enqueue(n("platinum", Tier.PLATINUM))
    assert q.current is not None and q.pending() == 2
    qtbot.waitUntil(lambda: q.pending() == 0 and q.current is None, timeout=3000)


def test_queue_plays_sound_per_tier(qtbot):
    played = []
    snd = type("S", (), {"play": lambda self, k: played.append(k), "fade_out": lambda self, k: None})()
    q = NotificationQueue(snd, speed=50, keyboard=False)
    q.enqueue(n()); q.enqueue(n("platinum", Tier.PLATINUM))
    qtbot.waitUntil(lambda: played == ["gold", "platinum"], timeout=2000)


def test_queue_logs_shown_and_painted(qtbot, caplog):
    caplog.set_level(logging.INFO, logger="guide2achieve")
    q = NotificationQueue(None, speed=20)
    q.enqueue(n())
    qtbot.waitUntil(lambda: q.current is None, timeout=3000)
    assert "shown: trophy" in caplog.text
    assert "closed: trophy" in caplog.text and "painted=True" in caplog.text


def test_queue_shakes_the_controller_on_impact(qtbot):
    shaken = []
    rumble = type("R", (), {"play": lambda self, tier: shaken.append(tier)})()
    q = NotificationQueue(None, speed=50, rumble=rumble)
    q.enqueue(n())
    qtbot.waitUntil(lambda: q.current is None, timeout=2000)
    assert shaken == [Tier.GOLD]


def test_trophy_arriving_in_the_pause_between_two_is_kept(qtbot):
    q = NotificationQueue(None, speed=20)
    q.enqueue(n())
    first = q.current
    with qtbot.waitSignal(first.finished, timeout=2000):
        pass
    q.enqueue(n())  # lands inside the pause after the first one
    qtbot.waitUntil(lambda: q.current is not None, timeout=1000)
    second, closed = q.current, []
    second.finished.connect(lambda: closed.append(1))
    qtbot.wait(180)  # longer than the pause, shorter than the notification
    assert q.current is second and not closed
    qtbot.waitUntil(lambda: bool(closed), timeout=2000)


def about(appid, key):
    return TrophyNotification("trophy", "T", "", "Gold", Tier.GOLD, None, appid, key)


def test_click_asks_for_the_achievement(qtbot):
    q, asked = NotificationQueue(None), []
    q.opened.connect(lambda appid, key: asked.append((appid, key)))
    q.enqueue(about(10, "A"))
    q.current.clicked.emit()
    assert asked == [(10, "A")]


def test_clicks_can_be_turned_off(qtbot):
    q = NotificationQueue(None)
    q.enqueue(n())  # a test without a picture: nothing to open, but the x closes it
    assert q.current.click_area is not None and not q.current.opens
    off = NotificationQueue(None)
    off.clickable = False
    off.enqueue(about(10, "A"))
    assert off.current.click_area is None


def test_shortcut_takes_the_trophy_on_screen_once(qtbot):
    q = NotificationQueue(None)
    assert q.take_recent() is None
    q.enqueue(about(10, "A"))
    assert q.take_recent() == (10, "A")
    assert q.current is None  # its details are open: the card leaves
    assert q.take_recent() is None


@pytest.mark.parametrize("seconds, found", ((9.0, (10, "A")), (11.0, None)))  # later it opens the panel as usual
def test_shortcut_still_finds_a_trophy_that_just_left(qtbot, monkeypatch, seconds, found):
    q = NotificationQueue(None, speed=50)
    q.enqueue(about(10, "A"))
    qtbot.waitUntil(lambda: q.current is None, timeout=2000)
    monkeypatch.setattr(q, "_since_last", lambda: seconds)
    assert q.take_recent() == found


def test_queue_tells_the_card_that_others_wait(qtbot):
    q = NotificationQueue(None)
    q.enqueue(n())
    first = q.current
    assert not first.crowded
    q.enqueue(n()); q.enqueue(n())
    assert first.crowded
    first.dismiss()
    qtbot.waitUntil(lambda: q.current is not None, timeout=1000)
    assert q.current.crowded
    q._items.clear()
    q.current.dismiss()


def test_platinum_returns_to_the_top_too(qtbot, monkeypatch):
    w, raised = PlatinumScene(n("platinum", Tier.PLATINUM), keyboard=False), []
    qtbot.addWidget(w)
    monkeypatch.setattr(w, "raise_", lambda: raised.append(1))
    w.start()
    for _ in range(40):
        w._tick()
    assert len(raised) >= 3


def shown_kinds(qtbot, trophies, platinum=False):
    q = NotificationQueue(None, speed=50, keyboard=False)
    shown, show = [], q._next

    def record():
        show()
        if q.current is not None:
            shown.append(q.current.n.kind)
    q._next = record
    q._pause.timeout.disconnect()
    q._pause.timeout.connect(record)
    for _ in range(trophies):
        q.enqueue(n())
    if platinum:
        q.enqueue(n("platinum", Tier.PLATINUM))
    qtbot.waitUntil(lambda: q.current is None and not q.pending() and not q._pause.isActive(), timeout=6000)
    return shown


def test_three_waiting_are_shown_one_by_one(qtbot):
    assert shown_kinds(qtbot, 4) == ["trophy"] * 4  # 1 on screen + 3 waiting


def test_four_waiting_are_merged(qtbot):
    assert shown_kinds(qtbot, 5) == ["trophy", "summary"]  # 1 on screen + 4 waiting


def test_platinum_is_never_merged_and_comes_last(qtbot):
    assert shown_kinds(qtbot, 6, platinum=True) == ["trophy", "summary", "platinum"]


def test_shortcut_leaves_the_platinum_on_screen(qtbot):
    """It comes once per game and closes only when the player wants: the panel opens beside it."""
    q = NotificationQueue(None, keyboard=False)
    q.enqueue(TrophyNotification("platinum", "P", "Game", "", Tier.PLATINUM, None, 10))
    assert q.take_recent() is None
    assert q.current is not None and q.current.isVisible()


def test_leaving_the_app_stops_listening_to_the_keys(qtbot):
    q, stopped = NotificationQueue(None, keyboard=False), []
    q.shutdown()  # nothing on screen
    q.enqueue(n("platinum", Tier.PLATINUM))
    q.current.holding.stop = lambda: stopped.append(1)
    q.shutdown()
    assert stopped == [1]
