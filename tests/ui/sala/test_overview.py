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
    assert "Fire" in v.header_text() and "Level" in v.header_text()
    assert v.row_items("closest") == ["Almost", "Started"]
    assert v.row_items("easiest")[0] == "Almost" or v.row_items("easiest")[0] == "Started"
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


def test_rows_are_links_not_draggable_tables(qtbot):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QAbstractItemView

    v = OverviewView(FakeIcons(), FakeCovers())
    qtbot.addWidget(v)
    v.set_data(("Fire", None), *library())
    opened = []
    v.open_game.connect(opened.append)
    for lst in v._rows.values():
        assert lst.dragDropMode() == QAbstractItemView.NoDragDrop and not lst.acceptDrops()
        assert not lst.dragEnabled() and lst.selectionMode() == QAbstractItemView.NoSelection
        assert lst.horizontalScrollBarPolicy() == Qt.ScrollBarAlwaysOff
    lst = v._rows["closest"]
    lst.itemClicked.emit(lst.item(0))
    assert opened == [int(lst.item(0).data(Qt.UserRole))]


def test_avatar_url_is_loaded_and_drawn(qtbot, tmp_path):
    from PySide6.QtGui import QColor, QPixmap

    img = tmp_path / "a.png"
    pm = QPixmap(8, 8)
    pm.fill(QColor("red"))
    pm.save(str(img))

    class Avatars:
        def path_for(self, _appid, url):
            return img if url == "https://avatars.steamstatic.com/x_full.jpg" else None

    v = OverviewView(FakeIcons(), FakeCovers(), Avatars())
    qtbot.addWidget(v)
    v.set_data(("Fire", "https://avatars.steamstatic.com/x_full.jpg"), *library())
    qtbot.waitUntil(lambda: v._header.avatar is not None, timeout=2000)


def test_dropping_a_game_card_on_another_row_does_not_copy_it(qtbot):
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QDragEnterEvent, QDragMoveEvent, QDropEvent
    from PySide6.QtWidgets import QApplication

    v = OverviewView(FakeIcons(), FakeCovers())
    qtbot.addWidget(v)
    v.set_data(("Fire", None), *library())
    v.resize(1000, 700)
    v.show()
    src, dst = v._rows["closest"], v._rows["rarest"]
    before = dst.count()
    mime = src.model().mimeData([src.model().index(0, 0)])
    acts, at = Qt.CopyAction | Qt.MoveAction, QPointF(40, 40)
    # a sequência que o Qt entrega num arraste real: entrar, mover e soltar
    QApplication.sendEvent(dst.viewport(), QDragEnterEvent(at.toPoint(), acts, mime, Qt.LeftButton, Qt.NoModifier))
    QApplication.sendEvent(dst.viewport(), QDragMoveEvent(at.toPoint(), acts, mime, Qt.LeftButton, Qt.NoModifier))
    QApplication.sendEvent(dst.viewport(), QDropEvent(at, acts, mime, Qt.LeftButton, Qt.NoModifier))
    assert dst.count() == before  # antes da correção o jogo virava um "ícone pequeno" na faixa de raras


def test_cards_have_fixed_size_and_pitch_whatever_the_name(qtbot):
    """Item rects used to follow the label width, and the Windows 11 style then drew covers overlapping."""
    from tests.ui.sala.helpers import ach, game

    names = ["Bit Heroes", "Cyberpunk 2077", "South Park The Fractured But Whole", "Terraria",
             "The Elder Scrolls V: Skyrim Special Edition", "Fallout 4"]
    games = [game(i + 1, 40, 39 - i, n) for i, n in enumerate(names)]
    achs = [ach(i + 1, f"a{i}", 2.0 + i, 1, n) for i, n in enumerate(names)]
    v = OverviewView(FakeIcons(), FakeCovers())
    qtbot.addWidget(v)
    v.resize(1400, 600)
    v.set_data(("Fire", None), games, achs)
    v.show()
    for key, lst in v._rows.items():
        rects = [lst.visualItemRect(lst.item(i)) for i in range(lst.count())]
        assert len({(r.width(), r.height()) for r in rects}) == 1, key
        xs = [r.x() for r in rects]
        assert len({b - a for a, b in zip(xs, xs[1:])}) == 1, (key, xs)
