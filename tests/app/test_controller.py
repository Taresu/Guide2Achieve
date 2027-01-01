import logging

from guide2achieve.app.controller import Controller
from guide2achieve.core.detector import PlatinumEvent, UnlockEvent
from guide2achieve.core.journey import Journey
from guide2achieve.core.tiers import Tier


class FakeQueue:
    def __init__(self):
        self.items = []

    def enqueue(self, n):
        self.items.append(n)


class FakeRarity:
    def __init__(self, data):
        self.data = data

    def percentages(self, appid):
        return self.data


class FakeIcons:
    def path_for(self, appid, icon):
        return None


def test_controller_preserves_order_and_enqueues(qtbot, defA):
    q = FakeQueue()
    c = Controller(q, FakeRarity({"A": 4.0}), FakeIcons(), "english", name_for=lambda a: "Game")
    c.handle([UnlockEvent(10, defA, "A", 1), PlatinumEvent(10, 1)])
    qtbot.waitUntil(lambda: [x.kind for x in q.items] == ["trophy", "platinum"], timeout=2000)
    assert q.items[0].tier is Tier.GOLD and q.items[0].title == "Elden Lord"
    assert q.items[1].headline == "Game"


def test_controller_disabled_drops(qtbot, defA):
    q = FakeQueue()
    c = Controller(q, FakeRarity({}), FakeIcons(), "english", enabled=False)
    c.handle([UnlockEvent(10, defA, "A", 1)])
    qtbot.wait(200)
    assert q.items == []
    c.set_enabled(True)
    c.handle([UnlockEvent(10, defA, "A", 1)])
    qtbot.waitUntil(lambda: len(q.items) == 1, timeout=2000)


def test_controller_survives_rarity_failure(qtbot, defA):
    class Boom:
        def percentages(self, appid):
            raise RuntimeError("x")

    q = FakeQueue()
    c = Controller(q, Boom(), FakeIcons(), "english")
    c.handle([UnlockEvent(10, defA, "A", 1)])
    qtbot.waitUntil(lambda: len(q.items) == 1, timeout=2000)
    assert q.items[0].tier is Tier.BRONZE


def test_controller_logs_detected_and_built(qtbot, caplog, defA):
    caplog.set_level(logging.INFO, logger="guide2achieve")
    q = FakeQueue()
    c = Controller(q, FakeRarity({}), FakeIcons(), "english")
    c.handle([UnlockEvent(10, defA, "A", 1)])
    qtbot.waitUntil(lambda: len(q.items) == 1, timeout=2000)
    assert "detected: app=10 A" in caplog.text and "built: app=10 A" in caplog.text


def test_controller_logs_drop_when_disabled(caplog, defA):
    caplog.set_level(logging.INFO, logger="guide2achieve")
    Controller(FakeQueue(), FakeRarity({}), FakeIcons(), "english", enabled=False).handle(
        [UnlockEvent(10, defA, "A", 1)])
    assert "notifications are off" in caplog.text


def test_controller_logs_build_failure(qtbot, caplog):
    def boom(appid):
        raise RuntimeError("no name")

    q = FakeQueue()
    c = Controller(q, FakeRarity({}), FakeIcons(), "english", name_for=boom)
    c.handle([PlatinumEvent(10, 1)])
    qtbot.waitUntil(lambda: "no name" in caplog.text, timeout=2000)
    assert q.items == []


def test_platinum_carries_the_journey_and_survives_without_it(qtbot):
    q, story = FakeQueue(), Journey(3, 60, 2, None, (), None, None)
    c = Controller(q, FakeRarity({}), FakeIcons(), "english", journey_for=lambda appid: ("Game", story))
    c.handle([PlatinumEvent(10, 3)])
    qtbot.waitUntil(lambda: len(q.items) == 1, timeout=2000)
    assert q.items[0].journey is story

    def broken(appid):
        raise OSError("gone")
    c = Controller(q, FakeRarity({}), FakeIcons(), "english", journey_for=broken)
    c.handle([PlatinumEvent(10, 3)])
    qtbot.waitUntil(lambda: len(q.items) == 2, timeout=2000)
    assert q.items[1].kind == "platinum" and q.items[1].journey is None


def test_platinum_test_tells_the_story_of_a_real_game(qtbot):
    q, story = FakeQueue(), Journey(74, 60, 2, None, (), None, None)
    c = Controller(q, FakeRarity({}), FakeIcons(), "english", journey_for=lambda appid: ("Cookie", story))
    c.demo_platinum(lambda: 10)
    qtbot.waitUntil(lambda: len(q.items) == 1, timeout=2000)
    assert (q.items[0].headline, q.items[0].journey) == ("Cookie", story) and q.items[0].detail.startswith("74/74")
    c.demo_platinum(lambda: None)  # no game yet: the plain sample
    qtbot.waitUntil(lambda: len(q.items) == 2, timeout=2000)
    assert q.items[1].kind == "platinum" and q.items[1].journey is None
