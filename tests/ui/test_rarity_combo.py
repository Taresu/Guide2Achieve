import pytest

from guide2achieve.ui.panel import PanelWindow
from guide2achieve.ui.sala.missing_view import MissingView
from guide2achieve.ui.sala.next_view import NextView
from tests.helpers import FakeIcons


@pytest.mark.parametrize("make", [lambda: PanelWindow(FakeIcons(), embedded=True), lambda: MissingView(FakeIcons()),
                                  lambda: NextView(FakeIcons(), FakeIcons())], ids=["panel", "missing", "next"])
def test_rarity_filter_is_dark_and_has_no_frame_around_the_arrow(qtbot, make):
    w = make()
    qtbot.addWidget(w)
    w.resize(900, 600)
    w.show()
    combo = w._rarity
    img = combo.grab().toImage()
    right, bottom = img.width(), img.height()
    for y in (3, bottom - 4):  # above and below the arrow
        assert {img.pixelColor(x, y).name() for x in range(right - 40, right - 6)} == {"#1a2340"}
    middle = {img.pixelColor(x, bottom // 2).name() for x in range(right - 24, right - 8)}
    assert len(middle) > 1                                  # and the arrow is there
