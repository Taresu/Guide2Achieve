"""Ícone na bandeja e menu."""

from __future__ import annotations

from PySide6.QtGui import QAction, QActionGroup, QCursor, QIcon
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from guide2achieve import strings
from guide2achieve.app.autostart import is_autostart, launch_command, set_autostart
from guide2achieve.app.settings import Settings
from guide2achieve.core.presenter import TrophyNotification
from guide2achieve.core.tiers import Tier
from guide2achieve.ui.trophies import trophy_pixmap


def trophy_icon() -> QIcon:
    return QIcon(trophy_pixmap(Tier.GOLD, 64))


class Tray:
    def __init__(self, settings: Settings, save, controller, queue, sound,
                 open_panel=None, record_combo=None, pauser=None, restart=None,
                 open_sala=None, open_key=None) -> None:
        self._pauser = pauser
        self._settings = settings
        self._save = save
        self._controller = controller
        self._queue = queue
        self._sound = sound
        self.icon = QSystemTrayIcon(trophy_icon())
        self.icon.setToolTip(strings.TRAY_TOOLTIP)
        menu = QMenu()
        self._menu = menu
        self._check(menu, strings.MENU_NOTIFICATIONS, settings.notifications_enabled, self._toggle_notifications)
        self._check(menu, strings.MENU_SOUND, settings.sound_enabled, self._toggle_sound)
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
        menu.addAction(strings.MENU_TEST).triggered.connect(self._test_trophy)
        menu.addAction(strings.MENU_TEST_PLATINUM).triggered.connect(self._test_platinum)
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
        if restart is not None:
            menu.addAction(strings.MENU_RESTART).triggered.connect(lambda: restart())
        menu.addAction(strings.MENU_QUIT).triggered.connect(QApplication.quit)
        self.icon.setContextMenu(menu)
        self.icon.activated.connect(self._on_activated)

    def _on_activated(self, reason) -> None:
        # botão esquerdo também abre o menu (o direito o Qt já trata via setContextMenu)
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

    def _toggle_notifications(self, on: bool) -> None:
        self._settings.notifications_enabled = on
        self._controller.set_enabled(on)
        self._save()

    def _toggle_pause(self, on: bool) -> None:
        self._settings.pause_game = on
        self._pauser.enabled = on
        self._save()

    def _toggle_sound(self, on: bool) -> None:
        self._settings.sound_enabled = on
        self._sound.set_muted(not on)
        self._save()

    def _toggle_autostart(self, on: bool) -> None:
        self._settings.autostart = on
        set_autostart(on, command=launch_command())
        self._save()

    def _test_trophy(self) -> None:
        self._queue.enqueue(TrophyNotification("trophy", strings.DEMO_TROPHY_TITLE, strings.TROPHY_HEADLINE,
                                               strings.DEMO_TROPHY_DETAIL, Tier.GOLD, None,
                                               strings.DEMO_TROPHY_DESC))

    def _test_platinum(self) -> None:
        self._queue.enqueue(TrophyNotification("platinum", strings.PLATINUM_TITLE, strings.DEMO_PLATINUM_GAME,
                                               strings.DEMO_PLATINUM_DETAIL, Tier.PLATINUM, None))
