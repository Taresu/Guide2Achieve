"""About window: the version, updates and links. Works with mouse, keyboard (arrows, Enter, Esc) and controller."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QEvent, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtWidgets import QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from guide2achieve import strings
from guide2achieve.ui.gamepad import GamepadWatcher, NavAction
from guide2achieve.ui.sound import assets_dir

REPO_URL = "https://github.com/Taresu/Guide2Achieve"
STYLE = """
QDialog { background: #0a1224; }
QLabel { color: #c9d0e0; font-size: 13px; }
QLabel#name { color: #eef0f6; font-size: 22px; font-weight: 700; }
QLabel#version { color: #9fb4ff; font-size: 14px; }
QLabel#legal { color: #8b93a7; font-size: 12px; }
QPushButton { color: #eef0f6; background: rgba(255,255,255,0.08); border: 2px solid transparent; border-radius: 8px;
              padding: 9px 14px; font-size: 13px; }
QPushButton:hover { background: rgba(255,255,255,0.16); }
QPushButton:focus { border-color: #9fb4ff; }
QPushButton:disabled { color: #8b93a7; }
QPushButton#update { background: #3b55c4; font-weight: 600; }
"""
_STEPS = {NavAction.UP: -1, NavAction.LEFT: -1, NavAction.DOWN: 1, NavAction.RIGHT: 1}
_KEYS = {Qt.Key_Up: NavAction.UP, Qt.Key_Left: NavAction.LEFT, Qt.Key_Down: NavAction.DOWN,
         Qt.Key_Right: NavAction.RIGHT, Qt.Key_Return: NavAction.CONFIRM, Qt.Key_Enter: NavAction.CONFIRM}


class AboutDialog(QDialog):
    def __init__(self, version: str, updates, install: Callable[[], None], gamepad: GamepadWatcher | None = None,
                 open_url: Callable[[str], object] | None = None, fixed_note: str = "") -> None:
        """`updates` is the UpdateManager; `fixed_note` explains a copy that doesn't update itself."""
        super().__init__()
        self._updates = updates
        self._install = install
        self._gamepad = gamepad
        self._open_url = open_url or (lambda url: QDesktopServices.openUrl(QUrl(url)))
        self._active = False
        self.setWindowTitle(strings.ABOUT_TITLE)
        self.setStyleSheet(STYLE)
        self.setFixedWidth(460)
        logo = QLabel()
        logo.setPixmap(QPixmap(str(assets_dir() / "app.png")).scaled(72, 72, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        name = QLabel(strings.APP_NAME)
        name.setObjectName("name")
        ver = QLabel(strings.ABOUT_VERSION.format(version=version))
        ver.setObjectName("version")
        ver.setTextInteractionFlags(Qt.TextSelectableByMouse)  # to paste in a bug report
        titles = QVBoxLayout()
        titles.addStretch(1)
        titles.addWidget(name)
        titles.addWidget(ver)
        titles.addStretch(1)
        head = QHBoxLayout()
        head.setSpacing(16)
        head.addWidget(logo)
        head.addLayout(titles, 1)
        self.status = QLabel(fixed_note)
        self.status.setTextFormat(Qt.PlainText)  # it may carry an error text
        self.status.setWordWrap(True)
        self.status.setVisible(bool(fixed_note))
        self.update_button = QPushButton()
        self.update_button.setObjectName("update")
        self.update_button.clicked.connect(self._on_update)
        self.update_button.setVisible(updates.enabled)
        grid = QGridLayout()
        grid.setSpacing(8)
        self._buttons = [self.update_button]
        for i, (text, url) in enumerate(((strings.ABOUT_NEWS, f"{REPO_URL}/releases"), (strings.ABOUT_SITE, REPO_URL),
                                         (strings.ABOUT_ISSUE, f"{REPO_URL}/issues"),
                                         (strings.ABOUT_PRIVACY, f"{REPO_URL}/blob/main/PRIVACY.md"))):
            b = QPushButton(text)
            b.clicked.connect(lambda _c=False, u=url: self._open_url(u))
            grid.addWidget(b, i // 2, i % 2)
            self._buttons.append(b)
        legal = QLabel(strings.ABOUT_LEGAL)
        legal.setObjectName("legal")
        legal.setWordWrap(True)
        close = QPushButton(strings.ABOUT_CLOSE)
        close.clicked.connect(self.close)
        self._buttons.append(close)
        for b in self._buttons:
            b.setAutoDefault(False)
            b.installEventFilter(self)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 20)
        lay.setSpacing(14)
        lay.addLayout(head)
        lay.addWidget(self.status)
        lay.addWidget(self.update_button)
        lay.addLayout(grid)
        lay.addWidget(legal)
        lay.addWidget(close)
        if updates.enabled:
            updates.available.connect(lambda _u: self._show_update())
            updates.up_to_date.connect(lambda _m: self._show_update())
            updates.failed.connect(lambda e, _m: self._say(strings.UPDATE_FAILED.format(error=e)))
            updates.install_failed.connect(lambda e: self._say(strings.UPDATE_FAILED.format(error=e)))
            self._say("")
            if updates.update is not None:
                self._show_update()
        if gamepad is not None:
            gamepad.nav.connect(self._on_pad)

    def open(self) -> None:
        self.show()
        self.raise_()
        self.activateWindow()
        self._focusable()[0].setFocus()

    # ---- updates ----
    def _say(self, text: str) -> None:
        self.status.setText(text)
        self.status.setVisible(bool(text))
        upd = self._updates.update
        self.update_button.setText(strings.ABOUT_CHECK if upd is None else strings.MENU_UPDATE_APPLY.format(label=upd.label))
        self._busy(False)

    def _show_update(self) -> None:
        upd = self._updates.update
        self._say(strings.UPDATE_NONE if upd is None else strings.ABOUT_AVAILABLE.format(label=upd.label))

    def _busy(self, on: bool) -> None:
        had_focus = self.update_button.hasFocus()
        self.update_button.setEnabled(not on)
        if on and had_focus:
            self._buttons[1].setFocus()

    def _on_update(self) -> None:
        if self._updates.update is None:
            self._say(strings.ABOUT_CHECKING)
            self._busy(True)
            self._updates.check(manual=False)  # the answer shows here, without a tray balloon
        else:
            self._say(strings.UPDATE_INSTALLING)
            self._busy(True)
            self._install()

    # ---- navigation ----
    def _focusable(self) -> list[QPushButton]:
        return [b for b in self._buttons if b.isEnabled() and not b.isHidden()]

    def handle_nav(self, action: NavAction) -> None:
        buttons = self._focusable()
        at = buttons.index(self.focusWidget()) if self.focusWidget() in buttons else -1
        if action in _STEPS:
            buttons[max(0, min(at + _STEPS[action], len(buttons) - 1))].setFocus()
        elif action is NavAction.CONFIRM and at >= 0:
            buttons[at].click()
        elif action is NavAction.BACK:
            self.close()

    def eventFilter(self, obj, e) -> bool:  # noqa: N802
        if e.type() == QEvent.KeyPress and e.key() in _KEYS:  # before the button, which has its own use for arrows
            self.handle_nav(_KEYS[e.key()])
            return True
        return super().eventFilter(obj, e)

    def _on_pad(self, action: NavAction) -> None:
        if self._active and self.isVisible():
            self.handle_nav(action)

    def _set_active(self, on: bool) -> None:
        if on != self._active and self._gamepad is not None:
            self._gamepad.set_nav(on, grab=False)
        self._active = on

    def changeEvent(self, e) -> None:  # noqa: N802
        if e.type() == QEvent.ActivationChange:
            self._set_active(self.isActiveWindow())
        super().changeEvent(e)

    def hideEvent(self, e) -> None:  # noqa: N802
        self._set_active(False)
        super().hideEvent(e)
