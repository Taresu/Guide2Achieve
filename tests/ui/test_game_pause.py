from guide2achieve.ui.game_pause import GamePauser


def test_pause_then_resume_send_key():
    sent = []
    p = GamePauser("esc", send=sent.append)
    p.pause()
    assert sent == ["esc"] and p.paused
    p.resume()
    assert sent == ["esc", "esc"] and not p.paused


def test_resume_without_pause_does_nothing():
    sent = []
    GamePauser("esc", send=sent.append).resume()
    assert sent == []


def test_disabled_or_empty_key_never_sends():
    sent = []
    for p in (GamePauser("esc", enabled=False, send=sent.append), GamePauser("", send=sent.append)):
        p.pause(); p.resume()
    assert sent == []


def test_custom_key():
    sent = []
    p = GamePauser("p", send=sent.append)
    p.pause()
    assert sent == ["p"]


def test_send_failure_is_swallowed():
    def boom(k):
        raise RuntimeError("no X")
    p = GamePauser("esc", send=boom)
    p.pause()
    assert not p.paused


class FakeKeyboard:
    def __init__(self):
        self.events = []

    def press(self, k):
        import time
        self.events.append(("press", k, time.monotonic()))

    def release(self, k):
        import time
        self.events.append(("release", k, time.monotonic()))


def test_default_sender_holds_key_long_enough_for_games():
    from pynput.keyboard import Key

    from guide2achieve.ui.game_pause import tap_key

    kb = FakeKeyboard()
    tap_key("esc", hold_ms=120, keyboard=kb)
    (p, kp, t0), (r, kr, t1) = kb.events
    assert (p, r, kp, kr) == ("press", "release", Key.esc, Key.esc)
    assert (t1 - t0) * 1000 >= 110  # an instant tap vanishes between two of the game's frames
    kb2 = FakeKeyboard()
    tap_key("p", hold_ms=0, keyboard=kb2)
    assert [e[1] for e in kb2.events] == ["p", "p"]


def test_hold_is_configurable():
    p = GamePauser("esc", hold_ms=250, send=lambda k: None)
    assert p.hold_ms == 250 and p.focus_delay_ms() == 310
