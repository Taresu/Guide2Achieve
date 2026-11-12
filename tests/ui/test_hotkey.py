from guide2achieve.ui.hotkey import GlobalHotkey, is_valid_hotkey


def test_valid_hotkeys():
    assert is_valid_hotkey("<ctrl>+<shift>+a")
    assert not is_valid_hotkey("<ctrl>+<nope>")
    assert not is_valid_hotkey("")


def test_fire_emits(qtbot):
    h = GlobalHotkey("<ctrl>+<shift>+a")
    with qtbot.waitSignal(h.activated, timeout=1000):
        h._fire()


def test_start_without_display_returns_false(monkeypatch):
    monkeypatch.delenv("DISPLAY", raising=False)
    assert GlobalHotkey("<ctrl>+<shift>+a").start() is False


def test_invalid_spec_start_returns_false(monkeypatch):
    monkeypatch.setenv("DISPLAY", ":0")
    assert GlobalHotkey("<ctrl>+<nope>").start() is False


def test_release_hotkey_fires_only_after_all_keys_released():
    from pynput.keyboard import Key, KeyCode

    from guide2achieve.ui.hotkey import ReleaseHotKey

    h = ReleaseHotKey("<ctrl>+<shift>+a")
    a = KeyCode.from_char("a")
    assert h.press(Key.ctrl) is False and h.press(Key.shift) is False and h.press(a) is False
    assert h.release(a) is False and h.release(Key.shift) is False  # Ctrl ainda seguro
    assert h.release(Key.ctrl) is True  # tudo solto: agora sim (Esc não vira Ctrl+Shift+Esc)
    assert h.press(a) is False and h.release(a) is False  # "a" sozinho não dispara
