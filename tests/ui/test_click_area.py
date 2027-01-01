import pytest
from PySide6.QtCore import QPoint, QRect, Qt

from guide2achieve.ui.click_area import ClickArea


@pytest.fixture
def area(qtbot):
    """A card at 100,50 whose game holds the mouse: no click arrives as an event, only the pointer can be asked."""
    w, presses, got = ClickArea(), [], []
    w.pointer = lambda: presses.pop(0) if presses else None
    w.clicked.connect(lambda: got.append("click"))
    w.closed.connect(lambda: got.append("close"))
    w.setGeometry(100, 50, 300, 100)
    w.close_zone = QRect(260, 0, 40, 40)
    qtbot.addWidget(w)
    w.show()
    yield w, presses, got
    w.hide()


def press(qtbot, presses, x, y):
    presses.append((x, y))
    qtbot.wait(50)


def test_hears_clicks_the_game_keeps(qtbot, area):
    w, presses, got = area
    press(qtbot, presses, 150, 100)
    assert got == ["click"]


def test_hears_the_x(qtbot, area):
    w, presses, got = area
    press(qtbot, presses, 380, 60)
    assert got == ["close"]


def test_clicks_elsewhere_are_the_games(qtbot, area):
    w, presses, got = area
    press(qtbot, presses, 99, 100)
    press(qtbot, presses, 400, 100)
    assert got == []


def test_one_click_counts_once_by_both_ways(qtbot, area):
    w, presses, got = area
    press(qtbot, presses, 150, 100)
    qtbot.mouseClick(w, Qt.LeftButton, pos=QPoint(50, 50))
    assert got == ["click"]


def test_stops_asking_when_hidden_or_when_the_system_fails(qtbot, area):
    w, presses, got = area
    w.hide()
    assert not w._ask.isActive()

    def broken():
        raise OSError("display gone")
    w.pointer = broken
    w.show()
    qtbot.wait(60)
    assert not w._ask.isActive() and got == []
