from guide2achieve.app.panel_controller import PanelController
from guide2achieve.ui.gamepad import GamepadWatcher, NavAction
from guide2achieve.ui.panel import PanelWindow
from tests.helpers import FakeIcons, data


def setup(qtbot, loader):
    panel = PanelWindow(FakeIcons())
    qtbot.addWidget(panel)
    watcher = GamepadWatcher([6, 3], pattern="/nonexistent/js*")
    return panel, watcher, PanelController(panel, loader, watcher)


def test_toggle_opens_with_data_then_closes(qtbot):
    panel, watcher, c = setup(qtbot, lambda: data())
    c.toggle()
    qtbot.waitUntil(panel.isVisible, timeout=2000)
    assert watcher.nav_enabled and "Test Game" in panel.header_text()
    watcher.nav.emit(NavAction.DOWN)
    qtbot.waitUntil(lambda: panel.current_index() == 1, timeout=1000)
    c.toggle()
    qtbot.waitUntil(lambda: not panel.isVisible(), timeout=2000)
    assert not watcher.nav_enabled


def test_closing_by_back_disables_nav(qtbot):
    panel, watcher, c = setup(qtbot, lambda: data())
    c.toggle()
    qtbot.waitUntil(panel.isVisible, timeout=2000)
    panel.handle_nav(NavAction.BACK)
    assert not watcher.nav_enabled


def test_toggle_without_games_shows_message(qtbot):
    panel, watcher, c = setup(qtbot, lambda: None)
    c.toggle()
    qtbot.waitUntil(panel.isVisible, timeout=2000)
    assert "No game with achievements found yet." in panel.header_text()


def test_loader_error_shows_message(qtbot):
    def boom():
        raise RuntimeError("x")
    panel, watcher, c = setup(qtbot, boom)
    c.toggle()
    qtbot.waitUntil(panel.isVisible, timeout=2000)
    assert "No game" in panel.header_text()


class FakePauser:
    def __init__(self):
        self.calls = []

    def pause(self):
        self.calls.append("pause")

    def resume(self):
        self.calls.append("resume")


def test_pauses_running_game_before_open_and_resumes_after_close(qtbot):
    panel = PanelWindow(FakeIcons())
    qtbot.addWidget(panel)
    watcher = GamepadWatcher([6, 3], pattern="/nonexistent/js*")
    pauser = FakePauser()
    seen_visible = []
    pauser.pause = lambda: (seen_visible.append(panel.isVisible()), pauser.calls.append("pause"))
    c = PanelController(panel, lambda: data(is_running=True), watcher, pauser=pauser, focus_delay_ms=20)
    c.toggle()
    qtbot.waitUntil(panel.isVisible, timeout=2000)
    assert pauser.calls == ["pause"] and seen_visible == [False]  # paused with the game still focused
    c.toggle()
    qtbot.waitUntil(lambda: pauser.calls == ["pause", "resume"], timeout=2000)


def test_no_pause_when_showing_last_game(qtbot):
    panel = PanelWindow(FakeIcons())
    qtbot.addWidget(panel)
    watcher = GamepadWatcher([6, 3], pattern="/nonexistent/js*")
    pauser = FakePauser()
    c = PanelController(panel, lambda: data(is_running=False), watcher, pauser=pauser, focus_delay_ms=20)
    c.toggle()
    qtbot.waitUntil(panel.isVisible, timeout=2000)
    c.toggle()
    qtbot.wait(100)
    assert pauser.calls == []


def test_skip_pause_when_requested(qtbot):
    panel = PanelWindow(FakeIcons())
    qtbot.addWidget(panel)
    watcher = GamepadWatcher([6, 3], pattern="/nonexistent/js*")
    pauser = FakePauser()
    c = PanelController(panel, lambda: data(is_running=True), watcher, pauser=pauser, focus_delay_ms=20)
    c.toggle(skip_pause=True)  # e.g. combo with Select/Start (the game already paused) or the tray
    qtbot.waitUntil(panel.isVisible, timeout=2000)
    c.toggle()
    qtbot.wait(100)
    assert pauser.calls == []


def test_pad_combo_pauses_game_itself():
    from guide2achieve.app.panel_controller import combo_pauses_game

    assert combo_pauses_game([6, 4]) and combo_pauses_game([7, 0])
    assert not combo_pauses_game([4, 5])


def test_pause_is_sent_before_loading_finishes(qtbot):
    import threading

    panel = PanelWindow(FakeIcons())
    qtbot.addWidget(panel)
    watcher = GamepadWatcher([6, 3], pattern="/nonexistent/js*")
    pauser = FakePauser()
    gate = threading.Event()

    def slow_loader():
        gate.wait(2)
        return data(is_running=True)

    c = PanelController(panel, slow_loader, watcher, pauser=pauser, focus_delay_ms=20,
                        running=lambda: True)
    c.toggle()
    qtbot.waitUntil(lambda: pauser.calls == ["pause"], timeout=1000)  # pause right away, in parallel
    assert not panel.isVisible()
    gate.set()
    qtbot.waitUntil(panel.isVisible, timeout=2000)
    assert pauser.calls == ["pause"]


def test_panel_shows_immediately_and_takes_focus_after_pause_key(qtbot, monkeypatch):
    panel = PanelWindow(FakeIcons())
    qtbot.addWidget(panel)
    activations = []
    monkeypatch.setattr(panel, "activate", lambda: activations.append(1))
    watcher = GamepadWatcher([6, 3], pattern="/nonexistent/js*")
    pauser = FakePauser()
    c = PanelController(panel, lambda: data(is_running=True), watcher, pauser=pauser,
                        focus_delay_ms=400, running=lambda: True)
    c.toggle()
    qtbot.waitUntil(panel.isVisible, timeout=300)   # appears right away, without waiting for the pause
    assert activations == []                         # but still without taking the game's focus
    qtbot.waitUntil(lambda: activations == [1], timeout=2000)


def test_keyboard_press_shows_then_release_pauses_and_focuses(qtbot, monkeypatch):
    panel = PanelWindow(FakeIcons())
    qtbot.addWidget(panel)
    activations = []
    monkeypatch.setattr(panel, "activate", lambda: activations.append(1))
    watcher = GamepadWatcher([6, 3], pattern="/nonexistent/js*")
    pauser = FakePauser()
    c = PanelController(panel, lambda: data(is_running=True), watcher, pauser=pauser,
                        focus_delay_ms=50, running=lambda: True)
    c.key_pressed()
    qtbot.waitUntil(panel.isVisible, timeout=500)     # aparece no aperto
    assert pauser.calls == [] and activations == []    # Ctrl/Shift still held: no Esc
    c.key_released()
    assert pauser.calls == ["pause"]
    qtbot.waitUntil(lambda: activations == [1], timeout=1000)
    # second shortcut: press does nothing, release closes and unpauses
    c.key_pressed()
    assert panel.isVisible()
    c.key_released()
    qtbot.waitUntil(lambda: not panel.isVisible(), timeout=1000)
    qtbot.waitUntil(lambda: pauser.calls == ["pause", "resume"], timeout=1000)


def test_hotkey_ignored_while_blocked(qtbot):
    panel = PanelWindow(FakeIcons())
    qtbot.addWidget(panel)
    watcher = GamepadWatcher([6, 3], pattern="/nonexistent/js*")
    c = PanelController(panel, lambda: data(), watcher, blocked=lambda: True)
    c.key_pressed()
    c.key_released()
    qtbot.wait(100)
    assert not panel.isVisible()


def test_stats_change_reloads_open_panel_only(qtbot):
    calls = []

    def loader():
        calls.append(1)
        return data()

    panel, watcher, c = setup(qtbot, loader)
    c.stats_changed(10)                              # panel hidden: nothing to refresh
    assert calls == []
    c.toggle()
    qtbot.waitUntil(panel.isVisible, timeout=2000)
    calls.clear()
    c.stats_changed(99)                              # another game
    c.stats_changed(10)
    qtbot.waitUntil(lambda: calls == [1], timeout=2000)


def controller(qtbot, **kw):
    panel = PanelWindow(FakeIcons())
    qtbot.addWidget(panel)
    watcher = GamepadWatcher([6, 3], pattern="/nonexistent/js*")
    return panel, PanelController(panel, lambda: None, watcher, load_app=lambda appid: data(), **kw)


def test_open_achievement_shows_its_details(qtbot):
    panel, c = controller(qtbot)
    row = data().rows[-1]
    c.open_achievement(data().appid, row.api_name)
    qtbot.waitUntil(panel.isVisible, timeout=2000)
    assert panel.card_row.api_name == row.api_name
    assert panel.items()[panel.current_index()].row.api_name == row.api_name  # closing the card lands on it


def test_open_achievement_with_the_panel_already_open(qtbot):
    panel, c = controller(qtbot)
    first, last = data().rows[0], data().rows[-1]
    c.open_achievement(data().appid, first.api_name)
    qtbot.waitUntil(lambda: panel.card_row is not None, timeout=2000)
    c.open_achievement(data().appid, last.api_name)
    qtbot.waitUntil(lambda: panel.card_row is not None and panel.card_row.api_name == last.api_name, timeout=2000)
    assert panel.isVisible()


def test_shortcuts_open_the_recent_trophy_and_the_tray_does_not(qtbot):
    row, asked = data().rows[0], []
    def recent():
        asked.append(1)
        return data().appid, row.api_name
    panel, c = controller(qtbot, recent=recent)
    c.toggle(recent=True)
    qtbot.waitUntil(panel.isVisible, timeout=2000)
    assert panel.card_row.api_name == row.api_name
    c.toggle(recent=True)  # closing doesn't use it up
    assert not panel.isVisible() and asked == [1]
    c.key_pressed()
    qtbot.waitUntil(panel.isVisible, timeout=2000)
    assert panel.card_row.api_name == row.api_name
    c.key_released()
    panel.close_panel()
    c.toggle()
    qtbot.waitUntil(panel.isVisible, timeout=2000)
    assert panel.card_row is None and asked == [1, 1]


def test_unknown_achievement_opens_the_game(qtbot):
    panel, c = controller(qtbot)
    c.open_achievement(data().appid, "nope")
    qtbot.waitUntil(panel.isVisible, timeout=2000)
    assert panel.card_row is None and "Test Game" in panel.header_text()


def test_click_pauses_the_running_game(qtbot):
    pauser = FakePauser()
    panel, c = controller(qtbot, pauser=pauser, running=lambda: True, focus_delay_ms=20)
    c.open_achievement(data().appid, data().rows[0].api_name)
    qtbot.waitUntil(panel.isVisible, timeout=2000)
    assert pauser.calls == ["pause"]
