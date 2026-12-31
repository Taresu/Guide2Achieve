"""Trophy Room command bar: what each key or button does right now. Every command can also be clicked."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QPushButton, QWidget

from guide2achieve import strings
from guide2achieve.ui.gamepad import NavAction

Hint = tuple[tuple[NavAction, ...], str]  # (actions, what they do); a pair such as ← → is shown but not clickable

LEFT_RIGHT = (NavAction.LEFT, NavAction.RIGHT)
UP_DOWN = (NavAction.UP, NavAction.DOWN)
PAGES = (NavAction.NEXT_TAB,)
MARGIN = 16
_KEYS = {LEFT_RIGHT: "← →", UP_DOWN: "↑ ↓", PAGES: "Ctrl+Tab", (NavAction.CONFIRM,): "Enter", (NavAction.BACK,): "Esc",
         (NavAction.SORT,): "F3", (NavAction.REVERSE,): "F2", (NavAction.REVEAL_ALL,): "F4"}
_PAD = {LEFT_RIGHT: "✚ ← →", UP_DOWN: "✚ ↑ ↓", PAGES: "LB / RB", (NavAction.CONFIRM,): "▼", (NavAction.BACK,): "▶",
        (NavAction.SORT,): "◀", (NavAction.REVERSE,): "Start", (NavAction.REVEAL_ALL,): "▲"}


class HintBar(QWidget):
    triggered = Signal(object)  # NavAction

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("hints")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(
            "#hints { background: rgba(255,255,255,0.04); }"
            "QPushButton { color: #c9d0e0; background: transparent; border: none; border-radius: 8px;"
            " padding: 8px 12px; font-size: 13px; }"
            "QPushButton:enabled { background: rgba(255,255,255,0.07); }"
            "QPushButton:enabled:hover { background: rgba(255,255,255,0.16); }")
        self._buttons: list[QPushButton] = []
        self._shown: tuple | None = None

    def set_hints(self, hints: list[Hint], pad: bool) -> None:
        if (tuple(hints), pad) == self._shown:
            return
        self._shown = (tuple(hints), pad)
        while len(self._buttons) < len(hints):
            b = QPushButton(self)
            b.setFocusPolicy(Qt.NoFocus)
            b.clicked.connect(lambda _c=False, i=len(self._buttons): self.triggered.emit(self._shown[0][i][0][0]))
            self._buttons.append(b)
        for i, b in enumerate(self._buttons):
            b.setVisible(i < len(hints))
            if i < len(hints):
                actions, text = hints[i]
                b.setText(f"{(_PAD if pad else _KEYS)[actions]}  {text}")
                b.setEnabled(len(actions) == 1)
                b.setCursor(Qt.PointingHandCursor if len(actions) == 1 else Qt.ArrowCursor)

        self._arrange()

    def _arrange(self) -> None:
        """Left to right, on a second line when the window is narrow: no command gets cut."""
        x, y, line = MARGIN, 6, 0
        for b in self._buttons:
            if b.isHidden():
                continue
            size = b.sizeHint()
            if x > MARGIN and x + size.width() > self.width() - MARGIN:
                x, y = MARGIN, y + line + 6
            b.setGeometry(x, y, size.width(), size.height())
            x += size.width() + 8
            line = size.height()
        self.setFixedHeight(y + line + 6)

    def resizeEvent(self, e) -> None:  # noqa: N802
        super().resizeEvent(e)
        self._arrange()

    def texts(self) -> list[str]:
        return [b.text() for b in self._buttons if not b.isHidden()]

    def button(self, text: str) -> QPushButton:
        return next(b for b in self._buttons if not b.isHidden() and b.text().endswith(text))


def confirm(text: str | None = None) -> Hint:
    return ((NavAction.CONFIRM,), text or strings.NAV_OPEN)
