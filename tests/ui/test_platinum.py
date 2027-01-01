import pytest
from PySide6.QtCore import QObject, QRectF, Qt, Signal

from guide2achieve.core.journey import Journey, Rare
from guide2achieve.core.presenter import TrophyNotification
from guide2achieve.core.tiers import Tier
from guide2achieve.ui.gamepad import JsEvent
from guide2achieve.ui.overlay import NotificationQueue
from guide2achieve.ui.platinum import PlatinumScene


class Pad(QObject):
    raw = Signal(object)

    def __init__(self, devices):
        super().__init__()
        self.devices = list(devices)

    def active_devices(self):
        return self.devices


JOURNEY = Journey(42, 3405, 192, 23, tuple(Rare(f"Rare {i}", 2.0 * i, None) for i in (1, 2, 3)),
                  ("First", 1782355156), ("Last", 1798818927))
NOTHING = Journey(42, None, None, None, (), None, None)


def note(headline="Game", kind="platinum", tier=Tier.PLATINUM, journey=None):
    return TrophyNotification(kind, "PLATINUM", headline, "42/42 achievements", tier, None, journey=journey)


@pytest.fixture
def scene(qtbot):
    def build(speed=1.0, devices=(), headline="Game", journey=None):
        w = PlatinumScene(note(headline, journey=journey), speed, Pad(devices), keyboard=False)
        qtbot.addWidget(w)
        return w
    return build


def test_stays_open_while_a_controller_is_there(qtbot, scene):
    w = scene(speed=50, devices=["js0"])
    w.start()
    qtbot.wait(1200)  # a minute for the scene
    assert w.isVisible()


def test_closes_alone_without_any_input(qtbot, scene):
    w = scene(speed=50)
    with qtbot.waitSignal(w.finished, timeout=3000):
        w.start()
    assert w.t > 30


def test_unplugging_later_still_closes(qtbot, scene):
    w = scene(speed=50, devices=["js0"])
    w.start()
    qtbot.wait(900)
    with qtbot.waitSignal(w.finished, timeout=3000):
        w.gamepad.devices.clear()


def test_button_counts_only_after_the_hint(qtbot, scene):
    """B / ○ is often the run button: held in a fight, it must not close what the player hasn't seen."""
    w, now = scene(devices=["js0"]), [1.0]
    w.elapsed = lambda: now[0]
    w.start()
    w._tick()
    w.gamepad.raw.emit(JsEvent("button", 1, 1))
    with qtbot.assertNotEmitted(w.closing, wait=1200):
        pass
    now[0] = 5.1
    w._tick()
    with qtbot.waitSignal(w.closing, timeout=2000):
        w.gamepad.raw.emit(JsEvent("button", 1, 1))


def test_x_closes_it(qtbot, scene):
    w = scene(speed=10, devices=["js0"])
    w.accept_clicks()
    w.start()
    qtbot.waitUntil(lambda: w.click_area.isVisible(), timeout=2000)
    assert w.click_area.geometry() == w.hint_rect().toRect().translated(w.pos())
    with qtbot.waitSignal(w.finished, timeout=2000):
        qtbot.mouseClick(w.click_area, Qt.LeftButton)


def test_closing_is_announced_once(qtbot, scene):
    w, said = scene(speed=10, devices=["js0"]), []
    w.closing.connect(lambda: said.append(1))
    w.start()
    with qtbot.waitSignal(w.finished, timeout=2000):
        w.request_close()
        w.request_close()
    assert said == [1]


def test_calm_state_slows_the_timer(scene):
    w = scene(devices=["js0"])
    w.start()
    assert w._timer.interval() == 16
    w.seek(7.0)
    assert w._timer.interval() == 33
    w.request_close()
    w.seek(7.1)
    assert w._timer.interval() == 16


def test_long_game_name_is_elided(scene):
    w = scene(headline="W" * 300)
    w.seek(7.0)
    assert all(QRectF(w.rect()).contains(r) for r in (*w.text_rects(), w.hint_rect()))
    assert w.headline.endswith("…")


class Sound:
    def __init__(self):
        self.calls = []

    def play(self, kind):
        self.calls.append(("play", kind))

    def fade_out(self, kind):
        self.calls.append(("fade_out", kind))


def test_closing_fades_the_music_and_plays_the_farewell(qtbot):
    sound = Sound()
    q = NotificationQueue(sound, speed=10, gamepad=Pad(["js0"]), keyboard=False)
    q.enqueue(note())
    q.current.request_close()
    qtbot.waitUntil(lambda: q.current is None, timeout=2000)
    assert sound.calls == [("play", "platinum"), ("fade_out", "platinum"), ("play", "platinum_close")]


def test_queue_waits_for_the_platinum(qtbot):
    q = NotificationQueue(None, speed=50, gamepad=Pad(["js0"]), keyboard=False)
    q.enqueue(note())
    q.enqueue(note(kind="trophy", tier=Tier.BRONZE))
    qtbot.wait(900)
    assert q.pending() == 1 and isinstance(q.current, PlatinumScene)
    q.current.request_close()
    qtbot.waitUntil(lambda: q.pending() == 0 and q.current is not None, timeout=2000)
    assert q.current.n.kind == "trophy"
    qtbot.waitUntil(lambda: q.current is None, timeout=2000)


@pytest.mark.parametrize("t", (0.3, 1.8, 1.9, 2.4, 9.4, 13.4))
@pytest.mark.parametrize("journey", (None, JOURNEY))
def test_light_never_ends_in_a_cut_at_the_edge(scene, t, journey):
    w = scene(journey=journey)
    w.seek(t)
    img = w.grab().toImage()
    edge = [(x, y) for x in range(img.width()) for y in (0, img.height() - 1)]
    edge += [(x, y) for y in range(img.height()) for x in (0, img.width() - 1)]
    assert max(img.pixelColor(x, y).alpha() for x, y in edge) < 12


def image(w, t):
    w.seek(t)
    return w.grab().toImage()


def test_journey_tells_the_story_after_the_entrance(scene):
    told, plain = scene(journey=JOURNEY), scene()
    assert image(told, 6.9) == image(plain, 6.9)
    assert image(told, 12.5) != image(plain, 12.5)


def test_empty_journey_changes_nothing(scene):
    assert image(scene(journey=NOTHING), 12.5) == image(scene(), 12.5)


def test_numbers_count_up_and_say_what_they_are(scene):
    w = scene(journey=JOURNEY)
    assert w.stat_texts(1.0) == [("56.8 h", "played"), ("192", "days of journey"), ("23", "times opened")]
    assert w.stat_texts(0.5)[1][0] == "96"
    one = scene(journey=Journey(1, 40, 1, 1, (), None, None))
    assert one.stat_texts(1.0) == [("40 min", "played"), ("1", "day of journey"), ("1", "time opened")]


def test_unknown_numbers_leave_no_hole(scene):
    w = scene(journey=Journey(5, 600, None, None, (), None, None))
    assert w.stat_texts(1.0) == [("10 h", "played")]


def test_long_names_stay_inside_the_scene(scene):
    long = "W" * 200
    w = scene(journey=Journey(3, 999999, 9999, 9999, (Rare(long, 0.1, None),) * 3, (long, 1782355156), (long, 1798818927)))
    image(w, 13.0)
    assert all(QRectF(0, 0, 760, 680).contains(r) for r in w.journey_rects())
    assert all(t.endswith("…") for t in w.journey_names())


def test_motion_of_the_journey_runs_at_full_speed(scene):
    w = scene(devices=["js0"], journey=JOURNEY)
    w.start()
    w.seek(8.0)
    assert w._timer.interval() == 16
    w.seek(14.0)
    assert w._timer.interval() == 33


def test_no_x_when_it_takes_no_clicks(scene):
    with_x, without = scene(), scene()
    with_x.accept_clicks()
    assert image(with_x, 6.5) != image(without, 6.5)


def test_surprise_leaves_alone_even_with_a_controller(qtbot):
    from dataclasses import replace

    w = PlatinumScene(replace(note(), stay=20.0), 50, Pad(["js0"]), keyboard=False)
    qtbot.addWidget(w)
    with qtbot.waitSignal(w.finished, timeout=3000):
        w.start()
    assert 20 < w.t < 28


def test_queue_tells_which_platinum_was_shown(qtbot):
    from dataclasses import replace

    q, shown = NotificationQueue(speed=50, keyboard=False), []
    q.platinum_shown.connect(shown.append)
    assert not q.has_platinum()
    q.enqueue(TrophyNotification("trophy", "T", "", "", Tier.BRONZE, None, 9, "A"))
    q.enqueue(replace(note(), appid=10, stay=20.0))
    assert shown == [] and q.has_platinum()  # waiting is not seen
    qtbot.waitUntil(lambda: shown == [10], timeout=4000)
    assert q.has_platinum()
    qtbot.waitUntil(lambda: q.current is None and not q.has_platinum(), timeout=4000)
    q.enqueue(replace(note(), stay=20.0))  # a test: of no game
    assert shown == [10]
    qtbot.waitUntil(lambda: q.current is None, timeout=4000)
