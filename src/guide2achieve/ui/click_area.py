"""Invisible window over the open card: the only part of a notification that takes clicks."""

from __future__ import annotations

import struct
from collections.abc import Callable

from PySide6.QtCore import QPoint, QRect, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QGuiApplication, QPainter
from PySide6.QtWidgets import QWidget

from guide2achieve.ui.overlay_base import make_click_through

ASK_MS = 16
Pointer = Callable[[], tuple[int, int] | None]  # where the left button was pressed since the last question


class X11Pointer:
    """Hears each press from the X server, which tells it even while a game holds the mouse and gets every click."""

    def __init__(self) -> None:
        from Xlib import display
        from Xlib.ext import xinput

        self._display = display.Display()
        # python-xlib introduces itself as 2.0; the server tells presses during a grab only from 2.1 on
        xinput.XIQueryVersion(display=self._display.display, opcode=self._display.display.get_extension_major(xinput.extname),
                              major_version=2, minor_version=2)
        self._root = self._display.screen().root
        self._root.xinput_select_events([(xinput.AllMasterDevices, xinput.RawButtonPressMask)])
        self._press = xinput.RawButtonPress
        self._display.sync()

    def __call__(self) -> tuple[int, int] | None:
        pressed = False
        while self._display.pending_events():
            e = self._display.next_event()
            if getattr(e, "evtype", None) == self._press:
                pressed = pressed or self._button(e.data) == 1
        if not pressed:
            return None
        at = self._root.query_pointer()
        return at.root_x, at.root_y

    @staticmethod
    def _button(data) -> int:
        """XIRawEvent: device (2 bytes), time (4), then the button; python-xlib doesn't take it apart."""
        return struct.unpack_from("=HII", data)[2] if isinstance(data, bytes) else data.detail

    def close(self) -> None:
        self._display.close()


class ClickArea(QWidget):
    clicked = Signal()
    closed = Signal()  # the click was on the x

    def __init__(self) -> None:
        super().__init__(None)
        self.close_zone = QRect()
        self.pointer: Pointer | None = None
        self._own: X11Pointer | None = None
        self._taken = False  # one click may arrive both ways
        self._ask = QTimer(self)
        self._ask.setInterval(ASK_MS)
        self._ask.timeout.connect(self._look)
        make_click_through(self)
        self.setWindowFlag(Qt.WindowTransparentForInput, False)
        self.setCursor(Qt.PointingHandCursor)

    def showEvent(self, e) -> None:
        super().showEvent(e)
        self._taken = False
        if self.pointer is None and QGuiApplication.platformName() == "xcb":
            try:
                self.pointer = self._own = X11Pointer()
            except Exception:  # the clicks that arrive as events remain
                self.pointer = None
        if self.pointer is not None:
            self._ask.start()

    def hideEvent(self, e) -> None:
        self._ask.stop()
        if self._own is not None:
            own, self._own, self.pointer = self._own, None, None
            try:
                own.close()
            except Exception:
                pass
        super().hideEvent(e)

    def _look(self) -> None:
        try:
            pressed = self.pointer()
        except Exception:
            self._ask.stop()
            return
        if pressed is not None:
            k = self.devicePixelRatioF()
            at = QPoint(round(pressed[0] / k), round(pressed[1] / k)) - self.pos()
            if self.rect().contains(at):
                self._take(at)

    def _take(self, at: QPoint) -> None:
        if self._taken:
            return
        self._taken = True
        (self.closed if self.close_zone.contains(at) else self.clicked).emit()

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.LeftButton:
            self._take(e.position().toPoint())

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0, 1))  # Windows sends clicks on fully clear pixels to what is behind
        p.end()
