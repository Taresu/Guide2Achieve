import pytest
from PySide6.QtCore import QObject, QRectF, Qt, Signal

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


def note(headline="Game", kind="platinum", tier=Tier.PLATINUM):
    return TrophyNotification(kind, "PLATINUM", headline, "42/42 achievements", tier, None)


@pytest.fixture
def scene(qtbot):
    def build(speed=1.0, devices=(), headline="Game"):
        w = PlatinumScene(note(headline), speed, Pad(devices), keyboard=False)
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


def test_hold_closes_even_during_the_entrance(qtbot, scene):
    w = scene(devices=["js0"])
    w.start()
    with qtbot.waitSignal(w.finished, timeout=3000):
        w.gamepad.raw.emit(JsEvent("button", 1, 1))
    assert w.t < 2.5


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


@pytest.mark.parametrize("t", (0.3, 1.8, 1.9, 2.4, 9.4))
def test_light_never_ends_in_a_cut_at_the_edge(scene, t):
    w = scene()
    w.seek(t)
    img = w.grab().toImage()
    edge = [(x, y) for x in range(img.width()) for y in (0, img.height() - 1)]
    edge += [(x, y) for y in range(img.height()) for x in (0, img.width() - 1)]
    assert max(img.pixelColor(x, y).alpha() for x, y in edge) < 12
