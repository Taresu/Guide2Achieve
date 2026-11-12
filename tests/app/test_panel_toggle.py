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
    assert watcher.nav_enabled and "Jogo Teste" in panel.header_text()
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
    assert "Nenhum jogo com conquistas encontrado ainda." in panel.header_text()


def test_loader_error_shows_message(qtbot):
    def boom():
        raise RuntimeError("x")
    panel, watcher, c = setup(qtbot, boom)
    c.toggle()
    qtbot.waitUntil(panel.isVisible, timeout=2000)
    assert "Nenhum jogo" in panel.header_text()
