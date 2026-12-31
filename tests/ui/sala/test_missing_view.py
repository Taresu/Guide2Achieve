import time

from guide2achieve.services.library_db import AchRow
from guide2achieve.ui.gamepad import NavAction
from guide2achieve.ui.sala.missing_view import MissingModel, MissingView
from tests.helpers import FakeIcons


def r(i, pct, unlocked=None, name=None, desc="d", hidden=False, game="Game"):
    return AchRow(i % 3, game, f"A{i}", name or f"Achievement {i}", desc, hidden, "", "", pct, unlocked)


def names(m):
    return [x.api_name for x in m.rows()]


def test_missing_model_filters_bands_and_search(qtbot):
    m = MissingModel()
    m.set_rows([r(1, 80.0), r(2, 60.0), r(3, 12.0, unlocked=5), r(4, 0.05, name="Coração"), r(5, None)])
    m.apply("pending", set(), "", "percent", True)
    assert names(m) == ["A1", "A2", "A4", "A5"]
    m.apply("pending", {"50–75%", "0–0,1%"}, "", "percent", True)
    assert names(m) == ["A2", "A4"]
    m.apply("all", set(), "CORACAO", "percent", True)
    assert names(m) == ["A4"]
    m.apply("unlocked", set(), "", "percent", True)
    assert names(m) == ["A3"]


def test_missing_model_sorts_and_reverses(qtbot):
    m = MissingModel()
    m.set_rows([r(1, 30.0, name="b"), r(2, 70.0, name="a"), r(3, None, name="c")])
    m.apply("pending", set(), "", "percent", True)
    assert names(m) == ["A2", "A1", "A3"]          # no % always at the end
    m.apply("pending", set(), "", "percent", False)
    assert names(m) == ["A1", "A2", "A3"]
    m.apply("pending", set(), "", "name", False)
    assert names(m) == ["A2", "A1", "A3"]


def test_hidden_desc_not_shown_or_searchable(qtbot):
    m = MissingModel()
    m.set_rows([r(1, 10.0, desc="spoiler", hidden=True), r(2, 10.0, desc="spoiler", hidden=True, unlocked=3)])
    m.apply("all", set(), "spoiler", "percent", True)
    assert names(m) == ["A2"]                       # the unlocked one may; the locked hidden one doesn't leak


def test_hidden_name_stays_searchable_but_concealed():
    from guide2achieve import strings
    from guide2achieve.ui.sala.common import shown_name

    a = r(1, 10.0, name="Spoiler title", hidden=True)
    m = MissingModel()
    m.set_rows([a])
    m.apply("pending", set(), "spoiler", "name", False)
    assert m.rows() == [a]
    assert shown_name(a, set(), False) == strings.SECRET_NAME
    assert shown_name(a, {(a.appid, a.api_name)}, False) == a.name
    assert shown_name(a, set(), True) == a.name


def test_rarity_filter_combines_with_percent_and_search(qtbot):
    from guide2achieve.core.tiers import RarityBand

    v = MissingView(FakeIcons())
    qtbot.addWidget(v)
    v.set_rows([r(1, 0.5), r(2, 12), r(3, None)])
    v._rarity.setCurrentIndex(v._rarity.findData(RarityBand.LEGENDARY.value))
    assert names(v._model) == ["A1"]
    v._search.setText(RarityBand.LEGENDARY.label)
    assert names(v._model) == ["A1"]
    v._chips["10–15%"].setChecked(True)
    assert names(v._model) == []
    v._chips["10–15%"].setChecked(False)
    v._search.clear()
    v._rarity.setCurrentIndex(v._rarity.findData("unknown"))
    assert names(v._model) == ["A3"]


def test_missing_view_handles_10k_rows_quickly(qtbot):
    rows = [AchRow(i % 300, f"Game {i % 300}", f"A{i}", f"Achievement {i}", "d", False, "", "", float(i % 100), None)
            for i in range(10_000)]
    m = MissingModel()
    m.set_rows(rows)
    t = time.perf_counter()
    m.apply("pending", {"50–75%"}, "achievement 9", "percent", True)
    assert time.perf_counter() - t < 0.3
    assert m.rows() and all(50 <= x.percent < 75 for x in m.rows())


def test_compact_mode_row_height_and_nav(qtbot):
    v = MissingView(FakeIcons())
    qtbot.addWidget(v)
    v.set_rows([r(1, 80.0), r(2, 60.0)])
    assert v.row_height() == 64
    v.set_mode("compact")
    assert v.row_height() == 32
    v.handle_nav(NavAction.DOWN)
    assert v.current_index() == 1
    v.handle_nav(NavAction.SORT)
    assert v.sort == "name"
    v.handle_nav(NavAction.REVERSE)
    assert v.descending is False
    with qtbot.waitSignal(v.open_game) as sig:
        v.handle_nav(NavAction.CONFIRM)
    assert isinstance(sig.args[0], int)
    v.grab()


def test_hidden_achievement_is_concealed_until_clicked(qtbot):
    from guide2achieve import strings

    v = MissingView(FakeIcons())
    qtbot.addWidget(v)
    v.set_rows([r(1, 10.0, desc="spoiler", hidden=True), r(2, 20.0, desc="other spoiler", hidden=True)])
    rows = v._model.rows()
    assert [v.description_for(a) for a in rows] == [strings.SALA_SECRET, strings.SALA_SECRET]
    v._on_click(v._model.index(0))
    assert v.description_for(rows[0]) == rows[0].description      # only the clicked one
    assert v.description_for(rows[1]) == strings.SALA_SECRET


def test_reveal_all_secrets_link_toggles_and_reports(qtbot):
    v = MissingView(FakeIcons())
    qtbot.addWidget(v)
    v.set_rows([r(1, 10.0, desc="spoiler", hidden=True)])
    with qtbot.waitSignal(v.reveal_all_changed) as sig:
        v._on_link("secrets")
    assert sig.args == [True] and v.description_for(v._model.rows()[0]) == "spoiler"
    v.set_reveal_all(False)
    assert v.description_for(v._model.rows()[0]) != "spoiler"


def test_revealed_secret_without_description_says_so(qtbot):
    from guide2achieve import strings

    v = MissingView(FakeIcons())
    qtbot.addWidget(v)
    v.set_rows([r(1, 10.0, desc="", hidden=True)])
    v.set_reveal_all(True)
    assert v.description_for(v._model.rows()[0]) == strings.SALA_SECRET_UNKNOWN


def test_missing_view_progress_text(qtbot):
    from dataclasses import replace

    from guide2achieve import strings
    from guide2achieve.core.progress import Progress

    v = MissingView(FakeIcons())
    qtbot.addWidget(v)
    a = r(1, 20.0)
    assert v.progress_text_for(a) == ""
    assert v.progress_text_for(replace(a, progress=Progress(37, 100, "steam"))) == "37/100"
    assert v.progress_text_for(replace(a, progress=Progress(3, 10, "manual"))) == f"3/10 {strings.PROGRESS_MANUAL_MARK}"
    v.set_rows([replace(a, progress=Progress(37, 100, "steam"))])
    v.show()
    assert not v.grab().isNull()


def test_missing_model_tooltip_explains_unknown(qtbot):
    from dataclasses import replace

    from PySide6.QtCore import Qt

    from guide2achieve import strings
    from guide2achieve.core.progress import Progress

    m = MissingModel()
    m.set_rows([replace(r(1, 50.0), progress=Progress(0, 5, "unknown")), r(2, 40.0)])
    m.apply("pending", set(), "", "percent", True)
    assert m.data(m.index(0), Qt.ToolTipRole) == strings.PROGRESS_UNKNOWN_HELP_NOCOUNT   # no −1/+1 here
    assert m.data(m.index(1), Qt.ToolTipRole) is None


def test_missing_view_question_mark_shows_the_balloon(qtbot):
    from dataclasses import replace

    from guide2achieve import strings
    from guide2achieve.core.progress import Progress

    v = MissingView(FakeIcons())
    qtbot.addWidget(v)
    v.set_rows([replace(r(1, 50.0), progress=Progress(0, 500, "unknown")), r(2, 40.0)])
    v.resize(1000, 500)
    v.show()
    v.grab()
    rect = v.mark_rect(0)
    assert rect is not None and v.click_at(0, rect.center()) is True
    assert v.last_tip == strings.PROGRESS_UNKNOWN_HELP_NOCOUNT
    assert v.mark_rect(1) is None


def test_concealed_secret_row_is_drawn_differently(qtbot):
    def shot(reveal):
        v = MissingView(FakeIcons())
        qtbot.addWidget(v)
        v.set_rows([r(1, 50.0, hidden=True, desc="spoiler")])
        v.reveal_all = reveal
        v._refresh()
        v.resize(1000, 300)
        v.show()
        return v.grab().toImage(), v

    concealed, v = shot(False)
    revealed, _ = shot(True)
    rect = v._list.visualRect(v._model.index(0)).translated(v._list.viewport().mapTo(v, v._list.viewport().rect().topLeft()))
    diff = sum(concealed.pixelColor(x, y) != revealed.pixelColor(x, y)
               for x in range(rect.left(), rect.left() + 70) for y in range(rect.top(), rect.bottom()))
    assert diff > 150


def test_column_titles_sort_and_columns_never_overlap(qtbot):
    from PySide6.QtCore import QPoint, Qt

    from guide2achieve.ui.sala.missing_view import MissingView, columns
    from tests.helpers import FakeIcons
    from tests.ui.sala.helpers import library

    for width in (660, 899, 900, 1600):
        spans = sorted(columns(width).values())
        assert all(x + w < nx for (x, w), (nx, _w) in zip(spans, spans[1:])) and spans[0][1] >= 220
        assert spans[-1][0] + spans[-1][1] <= width
    v = MissingView(FakeIcons())
    qtbot.addWidget(v)
    v.resize(1200, 600)
    v.set_rows(library()[1])
    v.show()

    def click(col):
        qtbot.mouseClick(v._titles, Qt.LeftButton, pos=QPoint(columns(v.table_width())[col][0] + 5, 10))

    click("name")
    names = [a.name for a in v._model.rows()]
    assert v.sort == "name" and names == sorted(names)
    click("name")
    assert [a.name for a in v._model.rows()] == names[::-1]
    v.filt = "all"
    v.set_mode("compact")
    v.grab()
