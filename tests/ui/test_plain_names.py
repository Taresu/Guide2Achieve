"""Names from Steam and error texts are shown as they are, never read as HTML."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel

from guide2achieve.ui.sala.next_view import _GameRowWidget
from tests.ui.test_panel import make

MARKUP = '<img src="file:///tmp/x.png"> & <b>Game</b>'


def test_next_trophy_rows(qtbot):
    w = _GameRowWidget(MARKUP, f"50% · {MARKUP}", None, lambda: None)
    qtbot.addWidget(w)
    labels = {lbl.text(): lbl.textFormat() for lbl in w.findChildren(QLabel) if lbl.text()}
    assert labels == {MARKUP: Qt.PlainText, f"50% · {MARKUP}": Qt.PlainText}


def test_panel_header_and_card(qtbot):
    w = make(qtbot)
    assert w._title.textFormat() == Qt.PlainText
    assert w._card.title.textFormat() == Qt.PlainText
