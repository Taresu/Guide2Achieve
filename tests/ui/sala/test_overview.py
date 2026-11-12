from guide2achieve.ui.sala.overview import OverviewView
from tests.helpers import FakeIcons
from tests.ui.sala.helpers import library


class FakeCovers:
    def path_for(self, appid, _icon=""):
        return None


def test_overview_counts_and_rows(qtbot):
    v = OverviewView(FakeIcons(), FakeCovers())
    qtbot.addWidget(v)
    games, achs = library()
    v.set_data(("Fire", None), games, achs)
    assert "Fire" in v.header_text() and "Nível" in v.header_text()
    assert v.row_items("closest") == ["Quase", "Começado"]
    assert v.row_items("easiest")[0] == "Quase" or v.row_items("easiest")[0] == "Começado"
    assert v.row_items("rarest")[0] == "Nome i"
    v.grab()


def test_overview_see_all_signal(qtbot):
    v = OverviewView(FakeIcons(), FakeCovers())
    qtbot.addWidget(v)
    v.set_data(("Fire", None), *library())
    with qtbot.waitSignal(v.see_all) as sig:
        v._see_all_links["easiest"].linkActivated.emit("easiest")
    assert sig.args == ["easiest"]


def test_level_block_never_overlaps_counts(qtbot):
    from guide2achieve.ui.sala.overview import _Header

    h = _Header()
    qtbot.addWidget(h)
    v = OverviewView(FakeIcons(), FakeCovers())
    v.set_data(("Fire", None), *library())
    h.stats, h.name = v._header.stats, "Fire"
    h.resize(560, 96)
    assert h.level_left() >= h.counts_right() + 16
