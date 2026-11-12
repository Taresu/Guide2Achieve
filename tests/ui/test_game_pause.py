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
