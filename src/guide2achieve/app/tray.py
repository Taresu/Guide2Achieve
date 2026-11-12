"""Ícone na bandeja e menu."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QAction, QBrush, QColor, QCursor, QIcon, QLinearGradient, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from guide2achieve import strings
from guide2achieve.app.autostart import is_autostart, launch_command, set_autostart
from guide2achieve.app.settings import Settings
from guide2achieve.core.presenter import TrophyNotification
from guide2achieve.core.tiers import Tier


def trophy_icon() -> QIcon:
    pm = QPixmap(64, 64)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    g = QLinearGradient(QPointF(10, 6), QPointF(54, 58))
    g.setColorAt(0, QColor("#ffe28a"))
    g.setColorAt(1, QColor("#c99a1c"))
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(g))
    cup = QPainterPath()
    cup.moveTo(16, 8); cup.lineTo(48, 8); cup.lineTo(46, 26)
    cup.cubicTo(44, 36, 38, 40, 32, 40); cup.cubicTo(26, 40, 20, 36, 18, 26); cup.closeSubpath()
    p.drawPath(cup)
    p.drawRect(QRectF(29, 40, 6, 9))
    p.drawRoundedRect(QRectF(20, 49, 24, 7), 2, 2)
    p.setBrush(Qt.NoBrush)
    pen = p.pen(); pen.setStyle(Qt.SolidLine); pen.setColor(QColor("#c99a1c")); pen.setWidth(4); p.setPen(pen)
    p.drawArc(QRectF(6, 10, 16, 16), 90 * 16, 180 * 16)
    p.drawArc(QRectF(42, 10, 16, 16), 270 * 16, 180 * 16)
    p.end()
    return QIcon(pm)


class Tray:
    def __init__(self, settings: Settings, save, controller, queue, sound,
                 open_panel=None, record_combo=None) -> None:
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
        if open_panel is not None:
            menu.addAction(strings.MENU_OPEN_PANEL).triggered.connect(lambda: open_panel())
        if record_combo is not None:
            menu.addAction(strings.MENU_RECORD_COMBO).triggered.connect(lambda: record_combo())
        if open_panel is not None or record_combo is not None:
            menu.addSeparator()
        menu.addAction(strings.MENU_TEST).triggered.connect(self._test_trophy)
        menu.addAction(strings.MENU_TEST_PLATINUM).triggered.connect(self._test_platinum)
        menu.addSeparator()
        self._check(menu, strings.MENU_AUTOSTART, is_autostart(), self._toggle_autostart)
        menu.addSeparator()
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

    def _toggle_notifications(self, on: bool) -> None:
        self._settings.notifications_enabled = on
        self._controller.set_enabled(on)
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
