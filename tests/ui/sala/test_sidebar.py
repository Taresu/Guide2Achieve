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
