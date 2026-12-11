from guide2achieve.ui.gamepad import NavAction
from guide2achieve.ui.sala.next_view import NextView
from tests.helpers import FakeIcons
from tests.ui.sala.helpers import library


class FakeCovers:
    def path_for(self, appid, _icon=""):
        return None


def test_next_view_by_game_and_overall_toggle(qtbot):
    v = NextView(FakeIcons(), FakeCovers())
    qtbot.addWidget(v)
    v.set_data(*library(), hidden=set())
    assert v.mode == "game" and v.items_text() == ["Almost · Nome d", "Started · Nome f"]
    v.handle_nav(NavAction.RIGHT)
    assert v.mode == "overall" and v.items_text()[0] == "Started · Nome f"   # started games only
    v.set_started_only(False)
    assert v.items_text()[0] == "Novo · Nome k"
    with qtbot.waitSignal(v.open_game) as sig:
        v.handle_nav(NavAction.CONFIRM)
    assert sig.args == [4]


def test_next_view_hide_game_emits_and_removes(qtbot):
    v = NextView(FakeIcons(), FakeCovers())
    qtbot.addWidget(v)
    v.set_data(*library(), hidden=set())
    with qtbot.waitSignal(v.hide_game) as sig:
        v.hide_game_at(0)
    assert sig.args == [1] and v.items_text() == ["Started · Nome f"]
    v.grab()


def test_next_view_filters_rarity_in_both_modes(qtbot):
    from guide2achieve.core.tiers import RarityBand
    from tests.ui.sala.helpers import ach, game

    v = NextView(FakeIcons(), FakeCovers())
    qtbot.addWidget(v)
    v.set_data([game(1, 2, 1, "G")], [ach(1, "a", 0.5), ach(1, "b", 60)], hidden=set())
    v._rarity.setCurrentIndex(v._rarity.findData(RarityBand.LEGENDARY.value))
    assert len(v.items_text()) == 1 and "Nome a" in v.items_text()[0]
    v.set_mode("overall")
    assert len(v.items_text()) == 1 and "Nome a" in v.items_text()[0]



def test_rows_show_the_game_cover_and_overall_rows_fit_without_side_scroll(qtbot, tmp_path):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QColor, QPixmap

    from guide2achieve.ui.sala.next_view import ACH_ROLE

    img = tmp_path / "c.png"
    pm = QPixmap(460, 215)
    pm.fill(QColor("red"))
    pm.save(str(img))

    class Covers:
        def path_for(self, appid, _icon=""):
            return img

    v = NextView(FakeIcons(), Covers())
    qtbot.addWidget(v)
    v.set_data(*library(), hidden=set())
    assert v._row_widgets
    qtbot.waitUntil(lambda: all(w.cover.pixmap() is not None and not w.cover.pixmap().isNull()
                                for _a, w in v._row_widgets), timeout=3000)
    v.set_mode("overall")
    assert v._list.horizontalScrollBarPolicy() == Qt.ScrollBarAlwaysOff
    rows = [v._list.item(i).data(ACH_ROLE) for i in range(v._list.count())]
    assert rows and all(r is not None for r in rows)


def test_overall_hidden_achievement_reveals_on_click(qtbot):
    from guide2achieve import strings
    from tests.ui.sala.helpers import ach, game

    v = NextView(FakeIcons(), FakeCovers())
    qtbot.addWidget(v)
    from dataclasses import replace

    a = replace(ach(1, "s", 50.0), hidden=True, description="spoiler")
    v.set_data([game(1, 2, 1, "G")], [a, ach(1, "t", 60.0, 1)], hidden=set())
    v.set_mode("overall")
    v.set_started_only(False)
    assert v.description_for(a) == strings.SALA_SECRET
    assert strings.SECRET_NAME in v.items_text()[0]
    v._on_item_clicked(v._list.item(0))
    assert v.description_for(a) == "spoiler"
    v.set_reveal_all(False)
    assert v.description_for(a) == "spoiler"              # stays revealed: it was clicked
    with qtbot.waitSignal(v.reveal_all_changed) as sig:
        v._on_secrets_link("secrets")
    assert sig.args == [True]


def test_next_by_game_conceals_name_and_reveal_all_updates_it(qtbot):
    from dataclasses import replace
    from guide2achieve import strings
    from tests.ui.sala.helpers import ach, game

    a = replace(ach(1, "s", 50.0), hidden=True, name="A spoiler")
    v = NextView(FakeIcons(), FakeCovers())
    qtbot.addWidget(v)
    v.set_data([game(1, 2, 1, "G")], [a], hidden=set())
    assert strings.SECRET_NAME in v.items_text()[0]
    assert "A spoiler" not in v._row_widgets[0][1].findChild(type(v._row_widgets[0][1].cover), "subtitle").text()
    v.set_reveal_all(True)
    assert "A spoiler" in v.items_text()[0]


def test_next_view_shows_progress(qtbot):
    from dataclasses import replace

    from guide2achieve.core.progress import Progress

    games, achs = library()
    achs = [replace(a, progress=Progress(37, 100, "steam")) if a.unlocked_at is None else a for a in achs]
    v = NextView(FakeIcons(), FakeCovers())
    qtbot.addWidget(v)
    v.set_data(games, achs, hidden=set())
    assert v.progress_text_for(achs[3]) == "37/100"
    assert any("37/100" in w.findChild(type(w.cover), "subtitle").text() for _a, w in v._row_widgets)
    v.set_mode("overall")
    v.set_started_only(False)
    v.show()
    assert not v.grab().isNull()


def test_next_view_tooltip_explains_unknown(qtbot):
    from dataclasses import replace

    from guide2achieve import strings
    from guide2achieve.core.progress import Progress

    games, achs = library()
    achs = [replace(a, progress=Progress(0, 5, "unknown")) if a.unlocked_at is None else a for a in achs]
    v = NextView(FakeIcons(), FakeCovers())
    qtbot.addWidget(v)
    v.set_data(games, achs, hidden=set())
    assert v._list.item(0).toolTip() == strings.PROGRESS_UNKNOWN_HELP_NOCOUNT
    v.handle_nav(NavAction.RIGHT)
    assert v._list.item(0).toolTip() == strings.PROGRESS_UNKNOWN_HELP_NOCOUNT
