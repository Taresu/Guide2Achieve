from PySide6.QtCore import QObject, Qt, Signal

from guide2achieve import strings
from guide2achieve.app.updater import STABLE, Update
from guide2achieve.ui.about import REPO_URL, AboutDialog
from guide2achieve.ui.gamepad import NavAction


class Updates(QObject):
    available = Signal(object)
    up_to_date = Signal(bool)
    failed = Signal(str, bool)
    install_failed = Signal(str)

    def __init__(self, enabled=True):
        super().__init__()
        self.enabled, self.update, self.checks = enabled, None, []

    def check(self, manual=False):
        self.checks.append(manual)


def dialog(qtbot, updates, **kw):
    opened, installs = [], []
    d = AboutDialog("0.3.1", updates, lambda: installs.append(1), open_url=opened.append, **kw)
    qtbot.addWidget(d)
    d.open()
    return d, opened, installs


def test_checks_then_offers_and_installs_the_update(qtbot):
    u = Updates()
    d, _opened, installs = dialog(qtbot, u)
    assert d.update_button.text() == strings.ABOUT_CHECK and d.status.isHidden()
    d.update_button.click()
    assert u.checks == [False] and not d.update_button.isEnabled()
    u.up_to_date.emit(False)
    assert d.status.text() == strings.UPDATE_NONE and d.update_button.isEnabled()
    u.update = Update(STABLE, "v9", "v9", "https://example/v9.zip")
    u.available.emit(u.update)
    assert "v9" in d.status.text() and "v9" in d.update_button.text()
    d.update_button.click()
    assert installs == [1] and not d.update_button.isEnabled()
    u.install_failed.emit("offline")
    assert "offline" in d.status.text() and d.update_button.isEnabled()


def test_a_copy_that_does_not_update_says_why(qtbot):
    d, _o, _i = dialog(qtbot, Updates(enabled=False), fixed_note="Use git")
    assert d.update_button.isHidden() and d.status.text() == "Use git"


def test_keyboard_and_controller_reach_every_button(qtbot):
    d, opened, _i = dialog(qtbot, Updates())
    for _ in range(4):
        qtbot.keyClick(d.focusWidget(), Qt.Key_Down)
        qtbot.keyClick(d.focusWidget(), Qt.Key_Return)
    assert opened == [f"{REPO_URL}/releases", REPO_URL, f"{REPO_URL}/issues", f"{REPO_URL}/blob/main/PRIVACY.md"]
    d.handle_nav(NavAction.UP)
    d.handle_nav(NavAction.CONFIRM)
    assert opened[-1] == f"{REPO_URL}/issues"
    d.handle_nav(NavAction.BACK)
    assert not d.isVisible()
    d.open()
    qtbot.keyClick(d, Qt.Key_Escape)
    assert not d.isVisible()
