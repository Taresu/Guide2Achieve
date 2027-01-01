from PySide6.QtCore import Qt

from guide2achieve import strings
from guide2achieve.ui.sala.sidebar import PAGES, Sidebar


def test_every_page_has_its_own_icon_and_color(qtbot):
    for lang in strings.LANGUAGES:
        strings.set_language(lang)
        assert len(strings.SALA_SECTIONS) == len(PAGES)
    assert len({draw for draw, _c in PAGES}) == len({c for _d, c in PAGES}) == len(PAGES)
    w = Sidebar(strings.SALA_SECTIONS)
    qtbot.addWidget(w)
    w.resize(w.width(), 400)
    w.show()
    w.setCurrentRow(1)
    img = w.grab().toImage()
    for i, (_draw, color) in enumerate(PAGES):
        r = w.visualItemRect(w.item(i))
        assert r.height() > 0 and len({img.pixelColor(x, y).name() for x in range(20, 42)
                                       for y in range(r.top(), r.bottom())}) > 2, color


def test_version_sits_below_the_last_page_when_there_is_room(qtbot):
    plain, footed = Sidebar(strings.SALA_SECTIONS), Sidebar(strings.SALA_SECTIONS, "Guide2Achieve 0.3.0")
    for height, same in ((600, False), (340, True)):
        for w in (plain, footed):
            qtbot.addWidget(w)
            w.resize(w.width(), height)
            w.show()
        assert (plain.grab().toImage() == footed.grab().toImage()) is same


def test_clicking_the_version_opens_about(qtbot):
    w = Sidebar(strings.SALA_SECTIONS, "Guide2Achieve 0.3.1")
    qtbot.addWidget(w)
    w.resize(w.width(), 600)
    w.show()
    clicks = []
    w.footer_clicked.connect(lambda: clicks.append(1))
    qtbot.mouseClick(w.viewport(), Qt.LeftButton, pos=w._footer_rect().center())
    assert clicks == [1]
    qtbot.mouseClick(w.viewport(), Qt.LeftButton, pos=w.visualItemRect(w.item(2)).center())
    assert clicks == [1] and w.currentRow() == 2
