"""Tray icon and menu."""

from __future__ import annotations

import random
import sys
import webbrowser
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QActionGroup, QCursor, QIcon, QImage
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from guide2achieve import strings
from guide2achieve.app.autostart import autostart_command, is_autostart, is_autostart_launch, set_autostart
from guide2achieve.app.settings import Settings
from guide2achieve.app.version import version_text
from guide2achieve.core.presenter import demo_notification
from guide2achieve.core.tiers import Tier
from guide2achieve.ui.trophies import trophy_pixmap


def should_announce_running(platform: str = sys.platform, argv: list[str] | None = None,
                            restarting: bool = False) -> bool:
    """Windows hides new tray icons behind the ^ arrow: say where the app is when the user opens it."""
    return platform == "win32" and not restarting and not is_autostart_launch(argv)


MENU_ICON = 16  # pixels: the desktop never draws it larger than this


def trophy_icon() -> QIcon:
    return QIcon(trophy_pixmap(Tier.GOLD, 64))


def no_update_note() -> str:
    """Why this copy doesn't update itself."""
    return strings.UPDATE_PORTABLE if getattr(sys, "frozen", False) else strings.UPDATE_DEV


def sample_picture(paths: list[Path], tries: int = 30) -> Path | None:
    """A random achievement picture in color: the gray ones are of locked achievements."""
    for path in random.sample(paths, min(tries, len(paths))):
        dot = QImage(str(path)).scaled(8, 8, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        if not dot.isNull() and max(dot.pixelColor(x, y).hsvSaturation() for x in range(8) for y in range(8)) > 60:
            return path
    return None


class Tray:
    def __init__(self, settings: Settings, save, controller, queue, sound,
                 open_panel=None, record_combo=None, pauser=None, restart=None,
                 open_sala=None, open_key=None, updates=None, clear_local_data=None, about=None, rumble=None,
                 pictures=lambda: [],
                 test_platinum=None) -> None:
        self._pictures = pictures
        self._test_platinum = test_platinum
        self._rumble = rumble
        self._pauser = pauser
        self._settings = settings
        self._save = save
        self._controller = controller
        self._queue = queue
        self._sound = sound
        self.icon = QSystemTrayIcon(trophy_icon())
        version = f"{strings.APP_NAME} {version_text(updates.installed if updates is not None else None)}"
        self.icon.setToolTip(f"{strings.TRAY_TOOLTIP}\n{version}")
        menu = QMenu()
        self._menu = menu
        self._check(menu, strings.MENU_NOTIFICATIONS, settings.notifications_enabled, self._toggle_notifications)
        self._check(menu, strings.MENU_SOUND, settings.sound_enabled, self._toggle_sound)
        if rumble is not None:
            self._check(menu, strings.MENU_VIBRATION, settings.vibration_enabled, self._toggle_vibration)
        self._check(menu, strings.MENU_CLICK_DETAILS, settings.click_details, self._toggle_click)
        self._check(menu, strings.MENU_PLATINUM_SURPRISE, settings.platinum_surprise, self._toggle_surprise)
        menu.addSeparator()
        if open_sala is not None:
            menu.addAction(strings.MENU_SALA).triggered.connect(lambda: open_sala())
        if open_key is not None:
            menu.addAction(strings.MENU_KEY).triggered.connect(lambda: open_key())
        if open_panel is not None:
            menu.addAction(strings.MENU_OPEN_PANEL).triggered.connect(lambda: open_panel())
        if record_combo is not None:
            menu.addAction(strings.MENU_RECORD_COMBO).triggered.connect(lambda: record_combo())
        if pauser is not None:
            self._check(menu, strings.MENU_PAUSE_GAME, settings.pause_game, self._toggle_pause)
        if open_panel is not None or record_combo is not None:
            menu.addSeparator()
        test_menu = menu.addMenu(strings.MENU_TEST)
        self.test_actions: dict[Tier, QAction] = {}
        for tier in Tier:
            act = test_menu.addAction(QIcon(trophy_pixmap(tier, MENU_ICON)), tier.label)
            act.triggered.connect(lambda _on=False, t=tier: self._test(t))
            self.test_actions[tier] = act
        menu.addSeparator()
        self._check(menu, strings.MENU_AUTOSTART, is_autostart(), self._toggle_autostart)
        menu.addSeparator()
        self._restart = restart
        lang_menu = menu.addMenu(strings.MENU_LANGUAGE)
        self.language_actions: dict[str, QAction] = {}
        group = QActionGroup(lang_menu)
        for code, name in strings.LANGUAGES.items():
            act = lang_menu.addAction(name)
            act.setCheckable(True)
            act.setChecked(code == settings.language)
            group.addAction(act)
            act.triggered.connect(lambda _on=False, c=code: self.set_language(c))
            self.language_actions[code] = act
        self.updates = updates
        self.update_action: QAction | None = None
        if updates is not None:
            self._build_updates_menu(menu, updates)
        if restart is not None:
            menu.addAction(strings.MENU_RESTART).triggered.connect(lambda: restart())
        menu.addAction(strings.MENU_PRIVACY).triggered.connect(
            lambda: webbrowser.open("https://github.com/Taresu/Guide2Achieve/blob/main/PRIVACY.md"))
        if clear_local_data is not None:
            menu.addAction(strings.MENU_CLEAR_DATA).triggered.connect(lambda: clear_local_data())
        menu.addSeparator()
        if about is not None:
            menu.addAction(strings.MENU_ABOUT).triggered.connect(lambda: about())
        menu.addAction(strings.MENU_QUIT).triggered.connect(QApplication.quit)
        self.icon.setContextMenu(menu)
        self.icon.activated.connect(self._on_activated)

    # ---- updates ----
    def _build_updates_menu(self, menu: QMenu, updates) -> None:
        sub = menu.addMenu(strings.MENU_UPDATES)
        if not updates.enabled:
            sub.addAction(no_update_note()).setEnabled(False)
            return
        group = QActionGroup(sub)
        self.channel_actions: dict[str, QAction] = {}
        for channel, label in (("stable", strings.MENU_UPDATE_STABLE),
                               ("testing", strings.MENU_UPDATE_TESTING.format(branch=self._settings.update_branch))):
            act = sub.addAction(label)
            act.setCheckable(True)
            act.setChecked(self._settings.update_channel == channel)
            group.addAction(act)
            act.triggered.connect(lambda _on=False, c=channel: updates.set_channel(c))
            self.channel_actions[channel] = act
        sub.addSeparator()
        sub.addAction(strings.MENU_UPDATE_CHECK).triggered.connect(lambda: updates.check(manual=True))
        # the update itself goes on the main menu, where it's seen
        self.update_action = QAction(self._menu)
        self.update_action.setVisible(False)
        self.update_action.triggered.connect(self.install_update)
        menu.insertAction(menu.actions()[0], self.update_action)
        self._notified: set[str] = set()
        updates.available.connect(self._on_update_available)
        updates.up_to_date.connect(self._on_up_to_date)
        updates.failed.connect(self._on_update_failed)
        updates.install_failed.connect(lambda e: self._message(strings.UPDATE_FAILED.format(error=e)))
        updates.installed_ok.connect(self._on_installed)

    def announce_running(self) -> None:
        self._message(strings.TRAY_RUNNING)

    def _message(self, text: str, title: str = "") -> None:
        self.icon.showMessage(title or strings.APP_NAME, text, QSystemTrayIcon.Information, 8000)

    def _on_update_available(self, upd) -> None:
        self.update_action.setText(strings.MENU_UPDATE_APPLY.format(label=upd.label))
        self.update_action.setVisible(True)
        if upd.ref not in self._notified:  # one balloon per new version, not one per check
            self._notified.add(upd.ref)
            self._message(strings.UPDATE_AVAILABLE.format(label=upd.label), strings.UPDATE_AVAILABLE_TITLE)

    def _on_up_to_date(self, manual: bool) -> None:
        self.update_action.setVisible(False)
        if manual:
            self._message(strings.UPDATE_NONE)

    def _on_update_failed(self, error: str, manual: bool) -> None:
        if manual:
            self._message(strings.UPDATE_FAILED.format(error=error))

    def install_update(self) -> None:
        self.update_action.setEnabled(False)
        self._message(strings.UPDATE_INSTALLING)
        self.updates.install()

    def _on_installed(self) -> None:
        QApplication.quit()  # the helper waits for this process to exit, reinstalls and starts the app

    def _on_activated(self, reason) -> None:
        # left click also opens the menu (Qt already handles right click via setContextMenu)
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self._menu.popup(QCursor.pos())

    @staticmethod
    def _check(menu: QMenu, label: str, value: bool, slot) -> QAction:
        act = menu.addAction(label)
        act.setCheckable(True)
        act.setChecked(value)
        act.toggled.connect(slot)
        return act

    def show(self) -> None:
        self.icon.show()

    def set_language(self, code: str) -> None:
        """Save the new language and restart so every window is rebuilt with it."""
        if code == self._settings.language:
            return
        self._settings.language = code
        self._save()
        if self._restart is not None:
            self._restart()

    def _test(self, tier: Tier) -> None:
        if tier is Tier.PLATINUM and self._test_platinum is not None:
            self._test_platinum()
            return
        self._queue.enqueue(demo_notification(tier, sample_picture(self._pictures())))

    def _toggle_notifications(self, on: bool) -> None:
        self._settings.notifications_enabled = on
        self._controller.set_enabled(on)
        self._save()

    def _toggle_pause(self, on: bool) -> None:
        self._settings.pause_game = on
        self._pauser.enabled = on
        self._save()

    def _toggle_click(self, on: bool) -> None:
        self._settings.click_details = on
        self._queue.clickable = on
        self._save()

    def _toggle_surprise(self, on: bool) -> None:
        self._settings.platinum_surprise = on
        self._save()

    def _toggle_vibration(self, on: bool) -> None:
        self._settings.vibration_enabled = on
        self._rumble.enabled = on
        self._save()

    def _toggle_sound(self, on: bool) -> None:
        self._settings.sound_enabled = on
        self._sound.set_muted(not on)
        self._save()

    def _toggle_autostart(self, on: bool) -> None:
        self._settings.autostart = on
        set_autostart(on, command=autostart_command())
        self._save()
