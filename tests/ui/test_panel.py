from PySide6.QtCore import Qt

from guide2achieve.core.panel_model import Filter, Sort
from guide2achieve.ui.gamepad import NavAction
from guide2achieve.ui.panel import PanelWindow
from tests.helpers import FakeIcons, data


def make(qtbot, **kw):
    w = PanelWindow(FakeIcons(), **kw)
    qtbot.addWidget(w)
    w.show_data(data())
    return w


def first_tier_section(w):
    return next(i for i in w.items() if i.kind == "section" and not i.recent)


def row_names(w):
    return [i.row.api_name for i in w.items() if i.row]


def test_rarity_filter_combines_with_search(qtbot):
    w = make(qtbot)
    target = next(i.row for i in w.items() if i.row and i.row.band)
    w._rarity.setCurrentIndex(w._rarity.findData(target.band.value))
    assert row_names(w) and all(i.row.band == target.band for i in w.items() if i.row)
    w._set_query("no matching achievement")
    assert not row_names(w)
    w._set_query(target.band.label)
    assert target.api_name in row_names(w)


def test_rarity_filter_displays_midpoint_color(qtbot):
    from guide2achieve.core.tiers import RarityBand
    from guide2achieve.ui.text_paint import rarity_color

    w = make(qtbot)
    band = RarityBand.COMMON
    icon = w._rarity.itemIcon(w._rarity.findData(band.value))
    assert icon.pixmap(14, 14).toImage().pixelColor(7, 7).name() == rarity_color(band.midpoint).name()
    assert w._rarity.findData("unknown") == -1


def test_rarity_filter_only_offers_categories_in_current_game(qtbot):
    from dataclasses import replace
    from guide2achieve.core.tiers import RarityBand

    w = make(qtbot)
    assert w._rarity.findData(RarityBand.LEGENDARY.value) == -1
    assert w._rarity.findData(RarityBand.ULTRA_RARE.value) >= 0
    assert w._rarity.findData(RarityBand.COMMON.value) < w._rarity.findData(RarityBand.ULTRA_RARE.value)
    single = replace(data(), rows=[next(row for row in data().rows if row.band is RarityBand.COMMON)])
    w.show_data(single)
    assert w._rarity.count() == 2
    assert w._rarity.findData(RarityBand.ULTRA_RARE.value) == -1


def test_rarity_filter_counts_obtained_over_available(qtbot):
    from guide2achieve.core.tiers import RarityBand

    w = make(qtbot)
    w._rarity.setCurrentIndex(w._rarity.findData(RarityBand.COMMON.value))
    assert "1/2 · 50%" in w.header_text()
    section = next(i for i in w.items() if i.kind == "section")
    assert section.count == (1, 2)
    w._rarity.setCurrentIndex(0)
    assert "2/4 · 50%" in w.header_text()


def test_flags_take_focus_and_stay_on_top(qtbot):
    w = PanelWindow(FakeIcons())
    qtbot.addWidget(w)
    f = w.windowFlags()
    assert f & Qt.WindowStaysOnTopHint and f & Qt.FramelessWindowHint
    assert not (f & Qt.WindowTransparentForInput) and not (f & Qt.WindowDoesNotAcceptFocus)
    assert w.width() == 560


def test_show_data_and_navigation(qtbot):
    w = make(qtbot)
    assert [i.kind for i in w.items()][:2] == ["section", "row"] and w.current_index() == 0
    w.handle_nav(NavAction.DOWN)
    assert w.current_index() == 1
    w.handle_nav(NavAction.UP)
    w.handle_nav(NavAction.UP)
    assert w.current_index() == 0  # doesn't go past the top
    for _ in range(20):
        w.handle_nav(NavAction.DOWN)
    assert w.current_index() == len(w.items()) - 1  # nem do fim


def test_header_texts(qtbot):
    w = make(qtbot)
    assert "Test Game" in w.header_text() and "2/4 · 50%" in w.header_text()
    w.show_data(data(is_running=False))
    assert "Last game: Test Game" in w.header_text()


def test_tabs_sort_and_collapse(qtbot):
    w = make(qtbot)
    w.handle_nav(NavAction.NEXT_TAB)
    assert w.filter is Filter.PENDING and row_names(w) == ["H", "S"]
    w.handle_nav(NavAction.PREV_TAB)
    w.handle_nav(NavAction.PREV_TAB)
    assert w.filter is Filter.HIDDEN
    w.handle_nav(NavAction.RIGHT)
    assert w.filter is Filter.ALL
    w.handle_nav(NavAction.SORT)
    assert w.sort is Sort.RARITY
    w.handle_nav(NavAction.CONFIRM)  # index 0 = Bronze section
    assert w.items()[0].collapsed
    w.handle_nav(NavAction.CONFIRM)
    assert not w.items()[0].collapsed


def test_reveal_single_and_all(qtbot):
    w = make(qtbot)
    idx = next(i for i, it in enumerate(w.items()) if it.row and it.row.api_name == "H")
    while w.current_index() < idx:
        w.handle_nav(NavAction.DOWN)
    w.handle_nav(NavAction.CONFIRM)
    assert "H" in w.revealed
    with qtbot.waitSignal(w.reveal_all_changed) as sig:
        w.handle_nav(NavAction.REVEAL_ALL)
    assert sig.args == [True] and w.reveal_all


def test_typing_goes_to_search_and_esc(qtbot):
    w = make(qtbot)
    w.open()
    qtbot.keyClicks(w, "silver")
    assert w.query == "silver" and row_names(w) == ["S"]
    qtbot.keyClick(w, Qt.Key_Backspace)
    assert w.query == "silve"
    qtbot.keyClick(w, Qt.Key_Escape)
    assert w.query == "" and w.isVisible()
    with qtbot.waitSignal(w.closed):
        qtbot.keyClick(w, Qt.Key_Escape)
    assert not w.isVisible()


def test_keyboard_shortcuts(qtbot):
    w = make(qtbot)
    w.open()
    qtbot.keyClick(w, Qt.Key_Down)
    assert w.current_index() == 1
    qtbot.keyClick(w, Qt.Key_Tab)
    assert w.filter is Filter.PENDING
    qtbot.keyClick(w, Qt.Key_Backtab)
    assert w.filter is Filter.ALL
    qtbot.keyClick(w, Qt.Key_F3)
    assert w.sort is Sort.RARITY
    qtbot.keyClick(w, Qt.Key_F4)
    assert w.reveal_all


def test_back_closes(qtbot):
    w = make(qtbot)
    w.open()
    with qtbot.waitSignal(w.closed):
        w.handle_nav(NavAction.BACK)


def test_message_mode(qtbot):
    w = PanelWindow(FakeIcons())
    qtbot.addWidget(w)
    w.show_message("No game with achievements found yet.")
    assert w.items() == [] and "No game" in w.header_text()
    w.handle_nav(NavAction.DOWN)  # doesn't break without items
    w.handle_nav(NavAction.CONFIRM)


def test_paints_without_error(qtbot):
    w = make(qtbot)
    w.open()
    w.grab()  # forces the delegate to paint sections and rows


def _big_data():
    from guide2achieve.app.panel_data import PanelData
    from guide2achieve.core.panel_model import build_rows
    from tests.helpers import d

    defs = [d(f"A{i}", i % 32, f"Achievement {i}", "a very long description " * 4) for i in range(120)]
    return PanelData(10, "Grande", build_rows(defs, {}, {f"A{i}": float(i % 90) for i in range(120)}, "english"), True)


def test_opens_scrolled_to_top_without_horizontal_scroll(qtbot):
    w = PanelWindow(FakeIcons())
    qtbot.addWidget(w)
    w.show_data(_big_data())
    w.open()
    qtbot.wait(300)
    assert w._list.verticalScrollBar().value() == 0
    assert w._list.horizontalScrollBarPolicy() == Qt.ScrollBarAlwaysOff
    for _ in range(40):
        w.handle_nav(NavAction.DOWN)
    qtbot.wait(50)
    assert w._list.verticalScrollBar().value() > 0
    w.close_panel()
    w.show_data(_big_data())
    w.open()
    qtbot.wait(300)
    assert w._list.verticalScrollBar().value() == 0


def test_mouse_click_toggles_section_and_selects_row(qtbot):
    w = make(qtbot)
    w.open()
    qtbot.wait(50)
    lst = w._list
    first = lst.visualRect(w._model.index(0)).center()
    qtbot.mouseClick(lst.viewport(), Qt.LeftButton, pos=first)
    assert w.items()[0].collapsed and w.current_index() == 0
    qtbot.mouseClick(lst.viewport(), Qt.LeftButton, pos=first)
    assert not w.items()[0].collapsed
    second = lst.visualRect(w._model.index(1)).center()
    qtbot.mouseClick(lst.viewport(), Qt.LeftButton, pos=second)
    assert w.current_index() == 1 and w.items()[1].kind == "row"


def test_section_label_shows_totals_and_percent(qtbot):
    from guide2achieve.ui.panel import section_text

    w = make(qtbot)
    assert section_text(first_tier_section(w)) == "▾  Bronze  1/2 (50%)"


def test_click_links_change_filter_sort_and_direction(qtbot):
    w = make(qtbot)
    w._on_link("filter:UNLOCKED")
    assert w.filter is Filter.UNLOCKED
    w._on_link("sort")
    assert w.sort is Sort.RARITY
    assert "Ascending" in w.sort_text()
    w._on_link("dir")
    assert w.reverse and "Descending" in w.sort_text()


def test_reverse_by_key_and_gamepad(qtbot):
    w = make(qtbot)
    w.open()
    qtbot.keyClick(w, Qt.Key_F2)
    assert w.reverse
    w.handle_nav(NavAction.REVERSE)
    assert not w.reverse


def test_reveal_single_hides_again_after_timeout(qtbot):
    w = PanelWindow(FakeIcons(), reveal_ms=150)
    qtbot.addWidget(w)
    w.show_data(data())
    idx = next(i for i, it in enumerate(w.items()) if it.row and it.row.api_name == "H")
    while w.current_index() < idx:
        w.handle_nav(NavAction.DOWN)
    w.handle_nav(NavAction.CONFIRM)
    assert "H" in w.revealed
    qtbot.waitUntil(lambda: "H" not in w.revealed, timeout=2000)


def test_closing_while_a_secret_is_revealed_leaves_no_timer_behind(qtbot):
    from PySide6.QtCore import QCoreApplication, QEvent

    w = PanelWindow(FakeIcons(), reveal_ms=50)
    w.show_data(data())
    idx = next(i for i, it in enumerate(w.items()) if it.row and it.row.api_name == "H")
    while w.current_index() < idx:
        w.handle_nav(NavAction.DOWN)
    w.handle_nav(NavAction.CONFIRM)
    w.deleteLater()
    QCoreApplication.sendPostedEvents(w, QEvent.Type.DeferredDelete)
    with qtbot.captureExceptions() as errors:
        qtbot.wait(150)
    assert errors == []


def test_click_on_secret_reveals_for_a_while(qtbot):
    w = PanelWindow(FakeIcons(), reveal_ms=150)
    qtbot.addWidget(w)
    w.show_data(data())
    w.open()
    qtbot.wait(50)
    idx = next(i for i, it in enumerate(w.items()) if it.row and it.row.api_name == "H")
    pos = w._list.visualRect(w._model.index(idx)).center()
    qtbot.mouseClick(w._list.viewport(), Qt.LeftButton, pos=pos)
    assert "H" in w.revealed
    qtbot.waitUntil(lambda: "H" not in w.revealed, timeout=2000)


def test_reveal_all_resets_on_each_open(qtbot):
    w = PanelWindow(FakeIcons(), reveal_all=True)
    qtbot.addWidget(w)
    w.show_data(data())
    assert w.reveal_all is False  # hidden achievements always start concealed


def test_header_uses_tier_bar_and_section_colors(qtbot):
    from PySide6.QtWidgets import QProgressBar

    from guide2achieve.ui.panel import selection_color

    w = make(qtbot)
    assert w._tier_bar.mastered is False
    assert not w.findChildren(QProgressBar)  # a barra azul saiu
    assert selection_color(first_tier_section(w), selected=True) != selection_color(first_tier_section(w), selected=False)
    bronze_sel = selection_color(first_tier_section(w), selected=True)
    gold_sec = next(i for i in w.items() if i.kind == "section" and not i.recent and i.tier.name == "GOLD")
    assert selection_color(gold_sec, selected=True) != bronze_sel  # medal color, not a fixed blue
    w.show_message("x")
    assert not w._tier_bar.isVisible()


def test_focus_outline_in_medal_color_and_light_sections(qtbot):
    from guide2achieve.ui.panel import focus_outline, selection_color

    w = make(qtbot)
    sec = first_tier_section(w)
    idle = selection_color(sec, selected=False)
    assert idle.alpha() <= 60                       # light title when not selected
    assert focus_outline(sec).alpha() == 255        # unmistakable focus (outline)
    gold = next(i for i in w.items() if i.kind == "section" and not i.recent and i.tier.name == "GOLD")
    assert focus_outline(gold) != focus_outline(sec)


def _open_card_on(w, api):
    idx = next(i for i, it in enumerate(w.items()) if it.row and it.row.api_name == api)
    while w.current_index() < idx:
        w.handle_nav(NavAction.DOWN)
    w.handle_nav(NavAction.CONFIRM)


def test_confirm_on_row_opens_detail_card_with_links(qtbot):
    opened = []
    w = PanelWindow(FakeIcons(), open_url=opened.append)
    qtbot.addWidget(w)
    w.show_data(data())
    _open_card_on(w, "S")
    assert w.card_row is not None and w.card_row.api_name == "S"
    assert w.card_index == 0
    w.handle_nav(NavAction.RIGHT)
    assert w.card_index == 1
    w.handle_nav(NavAction.CONFIRM)
    assert opened and opened[0].startswith("https://www.youtube.com/results?search_query=Test+Game+Silver")
    w.handle_nav(NavAction.BACK)                     # closes the card, not the panel
    assert w.card_row is None and w.filter is Filter.ALL


def test_hidden_row_first_confirm_reveals_second_opens_card(qtbot):
    w = PanelWindow(FakeIcons(), open_url=lambda u: None)
    qtbot.addWidget(w)
    w.show_data(data())
    _open_card_on(w, "H")
    assert "H" in w.revealed and w.card_row is None
    w.handle_nav(NavAction.CONFIRM)
    assert w.card_row is not None and w.card_row.api_name == "H"


def test_esc_closes_card_first(qtbot):
    w = PanelWindow(FakeIcons(), open_url=lambda u: None)
    qtbot.addWidget(w)
    w.show_data(data())
    w.open()
    _open_card_on(w, "S")
    qtbot.keyClick(w, Qt.Key_Escape)
    assert w.card_row is None and w.isVisible()
    w.grab()


def test_embedded_panel_is_plain_widget_and_back_signal(qtbot):
    w = PanelWindow(FakeIcons(), embedded=True)
    qtbot.addWidget(w)
    w.show_data(data(is_running=False))
    assert not (w.windowFlags() & Qt.WindowStaysOnTopHint)
    assert not w.sala_button_visible()  # doesn't make sense inside the Trophy Room
    closed = []
    w.closed.connect(lambda: closed.append(1))
    with qtbot.waitSignal(w.back_requested):
        w.handle_nav(NavAction.BACK)
    assert closed == []


def test_sala_button_only_without_running_game(qtbot):
    w = PanelWindow(FakeIcons())
    qtbot.addWidget(w)
    w.show_data(data(is_running=True))
    assert not w.sala_button_visible()
    w.show_data(data(is_running=False))
    assert w.sala_button_visible()
    with qtbot.waitSignal(w.open_sala_requested):
        w._sala_button.click()
    w.show_message("x")
    assert w.sala_button_visible()


def test_embedded_esc_goes_back_not_close(qtbot):
    w = PanelWindow(FakeIcons(), embedded=True)
    qtbot.addWidget(w)
    w.show_data(data(is_running=False))
    w.show()
    w.setFocus()
    with qtbot.waitSignal(w.back_requested):
        qtbot.keyClick(w, Qt.Key_Escape)


def test_meta_column_fits_the_longest_text(qtbot):
    from PySide6.QtGui import QFont, QFontMetrics

    from guide2achieve.ui.panel import meta_column_width

    f = QFont()
    f.setPixelSize(11)
    fm = QFontMetrics(f)
    long = "Unlocked on 2026-11-11"
    assert meta_column_width(fm, ["", ""]) == 130
    assert meta_column_width(fm, ["Common · 90.7%", long]) >= fm.horizontalAdvance(long) + 14


def test_row_progress_label(qtbot):
    from dataclasses import replace

    from guide2achieve import strings
    from guide2achieve.core.progress import Progress

    w = make(qtbot)
    row = w.items()[1].row
    assert w.progress_label(row) == ""
    assert w.progress_label(replace(row, progress=Progress(37, 100, "steam"))) == "37/100"
    assert w.progress_label(replace(row, progress=Progress(7, 50, "manual"))) == f"7/50 {strings.PROGRESS_MANUAL_MARK}"


def test_rows_with_progress_paint(qtbot):
    from dataclasses import replace

    from guide2achieve.app.panel_data import PanelData
    from guide2achieve.core.progress import Progress
    from tests.helpers import rows3

    rows = [replace(r, progress=Progress(3, 10, "manual")) if r.unlocked_at is None else r for r in rows3()]
    w = PanelWindow(FakeIcons())
    qtbot.addWidget(w)
    w.show_data(PanelData(10, "Test Game", rows, True))
    w.show()
    assert not w.grab().isNull()


def _manual_panel(qtbot, tmp_path, rows=None):
    from guide2achieve.app.panel_data import PanelData
    from guide2achieve.core.progress import ManualProgress
    from tests.helpers import rows3

    manual = ManualProgress(tmp_path / "manual_progress.json")
    w = PanelWindow(FakeIcons(), open_url=lambda u: None, manual=manual)
    qtbot.addWidget(w)
    w.show_data(PanelData(10, "Test Game", rows or rows3(), True))
    return w, manual


def _row(w, api):
    return next(i.row for i in w.items() if i.row and i.row.api_name == api)


def test_card_counter_buttons_step_manual_count(qtbot, tmp_path):
    w, manual = _manual_panel(qtbot, tmp_path)
    _open_card_on(w, "S")
    assert w.card_counter_visible()
    assert w.card_index == 2                         # [-1, +1, guides..., close]: starts on the first guide
    w.handle_nav(NavAction.LEFT)                     # index 1 is +1
    assert w.card_index == 1
    w.handle_nav(NavAction.CONFIRM)
    w.handle_nav(NavAction.CONFIRM)
    assert manual.get(10, "S") == 2
    assert w.progress_label(_row(w, "S")).startswith("2")
    assert w.card_row is not None and w.card_row.progress.current == 2   # card stays open on the same row
    w.handle_nav(NavAction.LEFT)                     # back to -1
    w.handle_nav(NavAction.CONFIRM)
    assert manual.get(10, "S") == 1


def test_card_has_no_counter_for_steam_progress(qtbot, tmp_path):
    from dataclasses import replace

    from guide2achieve.core.progress import Progress
    from tests.helpers import rows3

    rows = [replace(r, progress=Progress(3, 10, "steam")) if r.api_name == "S" else r for r in rows3()]
    opened = []
    w, _manual = _manual_panel(qtbot, tmp_path, rows)
    w._open_url = opened.append
    _open_card_on(w, "S")
    assert not w.card_counter_visible()
    w.handle_nav(NavAction.CONFIRM)                  # index 0 is the first guide, as before
    assert opened and opened[0].startswith("https://")


def test_arrow_keys_count_on_list(qtbot, tmp_path):
    w, manual = _manual_panel(qtbot, tmp_path)
    idx = next(i for i, it in enumerate(w.items()) if it.row and it.row.api_name == "S")
    while w.current_index() < idx:
        w.handle_nav(NavAction.DOWN)
    qtbot.keyClick(w, Qt.Key_Right)
    assert manual.get(10, "S") == 1
    qtbot.keyClick(w, Qt.Key_Left)
    qtbot.keyClick(w, Qt.Key_Left)
    assert manual.get(10, "S") == 0
    assert w.filter is Filter.ALL                    # the keyboard arrows don't switch the filter


def test_arrow_keys_do_not_count_while_searching(qtbot, tmp_path):
    w, manual = _manual_panel(qtbot, tmp_path)
    qtbot.keyClicks(w, "s")
    qtbot.keyClick(w, Qt.Key_Right)
    assert manual.for_app(10) == {}


def test_arrow_keys_do_not_count_unlocked_rows(qtbot, tmp_path):
    w, manual = _manual_panel(qtbot, tmp_path)
    idx = next(i for i, it in enumerate(w.items()) if it.row and it.row.api_name == "G")   # unlocked
    while w.current_index() < idx:
        w.handle_nav(NavAction.DOWN)
    qtbot.keyClick(w, Qt.Key_Right)
    assert manual.for_app(10) == {}


def test_dpad_still_switches_filter_with_manual_store(qtbot, tmp_path):
    w, manual = _manual_panel(qtbot, tmp_path)
    w.handle_nav(NavAction.RIGHT)
    assert w.filter is not Filter.ALL and manual.for_app(10) == {}


def test_update_data_keeps_view_state(qtbot):
    from dataclasses import replace

    from guide2achieve.app.panel_data import PanelData
    from guide2achieve.core.progress import Progress
    from tests.helpers import rows3

    w = PanelWindow(FakeIcons(), open_url=lambda u: None)
    qtbot.addWidget(w)
    w.show_data(data())
    w.handle_nav(NavAction.RIGHT)                    # filter: Locked
    pending = w.filter
    _open_card_on(w, "S")
    index = w.current_index()
    rows = [replace(r, progress=Progress(5, 10, "steam")) if r.api_name == "S" else r for r in rows3()]
    w.update_data(PanelData(10, "Test Game", rows, True))
    assert w.filter is pending and w.current_index() == index
    assert w.card_row is not None and w.card_row.progress == Progress(5, 10, "steam")
    assert w.progress_label(_row(w, "S")) == "5/10"
    w.update_data(PanelData(99, "Other", rows3(), True))   # another game: ignored
    assert w.progress_label(_row(w, "S")) == "5/10"
    w.update_data(None)                                     # loader failed: keep what is shown
    assert w.progress_label(_row(w, "S")) == "5/10"


def test_update_ignores_data_read_mid_write(qtbot):
    from dataclasses import replace

    w = make(qtbot)
    before = [(i.row.api_name, i.row.unlocked_at) for i in w.items() if i.row]
    broken = replace(data(), rows=[replace(r, unlocked_at=None) for r in data().rows], stats_ok=False)
    w.update_data(broken)
    assert [(i.row.api_name, i.row.unlocked_at) for i in w.items() if i.row] == before


def test_update_keeps_selected_achievement_when_rows_shift(qtbot):
    from guide2achieve.app.panel_data import PanelData
    from guide2achieve.core.panel_model import build_rows
    from tests.helpers import d

    defs = [d("X1", 0, "One"), d("X2", 1, "Two"), d("X3", 2, "Three")]
    pct = {"X1": 70.0, "X2": 60.0, "X3": 50.0}                  # all Bronze, all locked
    w = PanelWindow(FakeIcons(), open_url=lambda u: None)
    qtbot.addWidget(w)
    w.show_data(PanelData(10, "G", build_rows(defs, {}, pct, "english"), True))
    while not (w.items()[w.current_index()].row and w.items()[w.current_index()].row.api_name == "X2"):
        w.handle_nav(NavAction.DOWN)
    w.filter = Filter.PENDING
    w._rebuild()
    while not (w.items()[w.current_index()].row and w.items()[w.current_index()].row.api_name == "X2"):
        w.handle_nav(NavAction.DOWN)
    unlocked = build_rows(defs, {(1, 0): 5}, pct, "english")
    w.update_data(PanelData(10, "G", unlocked, True))       # X1 (above X2) unlocks and leaves the Locked list
    assert w.items()[w.current_index()].row.api_name == "X2"


def test_card_focus_starts_on_first_guide_with_counter(qtbot, tmp_path):
    opened = []
    w, manual = _manual_panel(qtbot, tmp_path)
    w._open_url = opened.append
    _open_card_on(w, "S")
    w.handle_nav(NavAction.CONFIRM)                  # ▼▼ still opens the first guide, as before
    assert opened and manual.for_app(10) == {}


def test_manual_count_stops_at_target(qtbot, tmp_path):
    from dataclasses import replace

    from guide2achieve.core.progress import Progress
    from tests.helpers import rows3

    rows = [replace(r, progress=Progress(2, 2, "manual")) if r.api_name == "S" else r for r in rows3()]
    w, manual = _manual_panel(qtbot, tmp_path, rows)
    manual.step(10, "S", 2)
    _open_card_on(w, "S")
    w.handle_nav(NavAction.LEFT)                     # +1
    w.handle_nav(NavAction.CONFIRM)
    assert manual.get(10, "S") == 2
    assert w.progress_label(_row(w, "S")).startswith("2/2")


def test_hidden_row_shows_counter_but_keeps_description_concealed(qtbot):
    from dataclasses import replace

    from guide2achieve import strings
    from guide2achieve.app.panel_data import PanelData
    from guide2achieve.core.progress import Progress
    from tests.helpers import rows3

    rows = [replace(r, progress=Progress(0, 5, "unknown")) if r.api_name == "H" else r for r in rows3()]
    w = PanelWindow(FakeIcons(), open_url=lambda u: None)
    qtbot.addWidget(w)
    w.show_data(PanelData(10, "Test Game", rows, True))
    h = _row(w, "H")
    assert w.progress_label(h) == "?/5"
    assert "H" not in w.revealed and h.hidden and not w.reveal_all   # description still concealed
    assert strings.PANEL_SECRET


def test_card_explains_unknown_and_counting_keeps_target(qtbot, tmp_path):
    from dataclasses import replace

    from guide2achieve.core.progress import Progress
    from tests.helpers import rows3

    rows = [replace(r, progress=Progress(0, 50, "unknown")) if r.api_name == "S" else r for r in rows3()]
    w, manual = _manual_panel(qtbot, tmp_path, rows)
    _open_card_on(w, "S")
    assert w.card_counter_visible() and not w.card_unknown_help_visible()   # only on demand
    w.step_manual(1)
    assert w.progress_label(_row(w, "S")) == "1/50 ✎"
    w.step_manual(-1)
    assert w.progress_label(_row(w, "S")) == "?/50"       # back to unknown, not "0/50 ✎"


def test_list_tooltip_explains_unknown(qtbot, tmp_path):
    from guide2achieve import strings

    w, _ = _manual_panel(qtbot, tmp_path, _unknown_rows(5))          # main panel: counting offered
    i = next(i for i, it in enumerate(w.items()) if it.row and it.row.api_name == "S")
    assert w._model.data(w._model.index(i), Qt.ToolTipRole) == strings.PROGRESS_UNKNOWN_HELP


def test_card_close_is_an_x_in_the_top_right(qtbot):
    from guide2achieve import strings

    w = make(qtbot)
    w.resize(560, 800)
    w.show()
    _open_card_on(w, "S")
    c = w._card
    close = c.buttons[-1]
    assert close.text() == "✕" and close.toolTip() == strings.CARD_CLOSE
    assert close.geometry().top() < c.title.geometry().bottom()           # on the title's line
    assert close.geometry().left() > c.title.geometry().left()            # to its right
    close.click()
    assert w.card_row is None


def test_card_help_button_shows_explanation_on_demand(qtbot, tmp_path):
    from dataclasses import replace

    from guide2achieve import strings
    from guide2achieve.core.progress import Progress
    from tests.helpers import rows3

    rows = [replace(r, progress=Progress(0, 50, "unknown")) if r.api_name == "S" else r for r in rows3()]
    w, manual = _manual_panel(qtbot, tmp_path, rows)
    _open_card_on(w, "S")
    c = w._card
    assert not c.help_btn.isHidden() and c.help_btn.text() == "?"
    assert c.help_btn.toolTip() == strings.PROGRESS_UNKNOWN_HELP
    assert not w.card_unknown_help_visible()
    assert w.card_index == 3                               # [-1, +1, ?, guides..., ✕]: first guide
    w.handle_nav(NavAction.LEFT)                           # onto ?
    w.handle_nav(NavAction.CONFIRM)
    assert w.card_unknown_help_visible()
    assert manual.for_app(10) == {}                        # ? never counts
    w.step_manual(1)                                       # the explanation stays open while counting
    assert w.card_unknown_help_visible()
    c.help_btn.click()
    assert not w.card_unknown_help_visible()


def test_card_without_unknown_has_no_help_button(qtbot, tmp_path):
    w, _ = _manual_panel(qtbot, tmp_path)
    _open_card_on(w, "S")
    assert w._card.help_btn.isHidden() and w.card_index == 2


def test_card_for_huge_target_has_no_counting_buttons(qtbot, tmp_path):
    from dataclasses import replace

    from guide2achieve import strings
    from guide2achieve.core.progress import Progress
    from tests.helpers import rows3

    rows = [replace(r, progress=Progress(0, 10**33, "unknown")) if r.api_name == "S" else r for r in rows3()]
    w, manual = _manual_panel(qtbot, tmp_path, rows)
    _open_card_on(w, "S")
    c = w._card
    assert not c.counter.isHidden() and c.minus.isHidden() and c.plus.isHidden()
    assert not c.help_btn.isHidden() and c.help_btn.toolTip() == strings.PROGRESS_UNKNOWN_HELP_NOCOUNT
    assert w.card_index == 1                                 # [?, guides..., ✕]: first guide
    assert c.count_title.text() == strings.CARD_TARGET
    w.step_manual(1)
    w.close_card()
    qtbot.keyClick(w, Qt.Key_Right)
    assert manual.for_app(10) == {}


def _unknown_rows(target=50):
    from dataclasses import replace

    from guide2achieve.core.progress import Progress
    from tests.helpers import rows3

    return [replace(r, progress=Progress(0, target, "unknown")) if r.api_name == "S" else r for r in rows3()]


def test_list_tooltip_without_manual_store_never_promises_buttons(qtbot):
    from guide2achieve import strings
    from guide2achieve.app.panel_data import PanelData

    w = PanelWindow(FakeIcons(), open_url=lambda u: None)          # Trophy Room's embedded panel: no store
    qtbot.addWidget(w)
    w.show_data(PanelData(10, "Test Game", _unknown_rows(), True))
    i = next(i for i, it in enumerate(w.items()) if it.row and it.row.api_name == "S")
    assert w._model.data(w._model.index(i), Qt.ToolTipRole) == strings.PROGRESS_UNKNOWN_HELP_NOCOUNT


def test_help_closes_when_the_card_is_reopened(qtbot, tmp_path):
    w, _ = _manual_panel(qtbot, tmp_path, _unknown_rows())
    _open_card_on(w, "S")
    w.toggle_card_help()
    w.close_card()
    w.open_card(_row(w, "S"))
    assert not w.card_unknown_help_visible()


def test_reload_keeps_focus_on_the_same_button(qtbot, tmp_path):
    from dataclasses import replace

    from guide2achieve.app.panel_data import PanelData
    from guide2achieve.core.progress import Progress

    rows = _unknown_rows()
    w, _ = _manual_panel(qtbot, tmp_path, rows)
    _open_card_on(w, "S")
    w.handle_nav(NavAction.LEFT)                                      # onto ?
    steam = [replace(r, progress=Progress(3, 50, "steam")) if r.api_name == "S" else r for r in rows]
    w.update_data(PanelData(10, "Test Game", steam, True))           # ? disappears
    assert w._card_buttons()[w.card_index] is w._card.buttons[0]      # first guide, not "Search the web"


def test_help_button_is_narrow_with_a_large_mark(qtbot, tmp_path):
    w, _ = _manual_panel(qtbot, tmp_path, _unknown_rows())
    _open_card_on(w, "S")
    assert w._card.help_btn.width() == 40


def test_card_description_bolds_the_amount(qtbot):
    from dataclasses import replace

    from guide2achieve.app.panel_data import PanelData
    from tests.helpers import rows3

    rows = [replace(r, desc="Have 1,000 coins") if r.api_name == "S" else r for r in rows3()]
    w = PanelWindow(FakeIcons(), open_url=lambda u: None)
    qtbot.addWidget(w)
    w.show_data(PanelData(10, "Test Game", rows, True))
    w.open_card(_row(w, "S"))
    assert w._card.desc.text() == "Have <b>1,000</b> coins"


def test_panel_has_an_x_to_close_with_the_mouse(qtbot):
    w = make(qtbot)
    w.show()
    assert w._close_button.text() == "✕" and not w._close_button.isHidden()
    with qtbot.waitSignal(w.closed):
        w._close_button.click()


def test_embedded_panel_has_no_x(qtbot):
    from guide2achieve.app.panel_data import PanelData
    from tests.helpers import rows3

    w = PanelWindow(FakeIcons(), embedded=True)
    qtbot.addWidget(w)
    w.show_data(PanelData(10, "Test Game", rows3(), False))
    assert w._close_button.isHidden()


def test_clicking_the_question_mark_shows_the_balloon(qtbot, tmp_path):
    from guide2achieve import strings

    w, _ = _manual_panel(qtbot, tmp_path, _unknown_rows(300))
    w.resize(560, 800)
    w.show()
    w.grab()                                                       # paint: the rows record where their ? is
    i = next(i for i, it in enumerate(w.items()) if it.row and it.row.api_name == "S")
    rect = w.mark_rect(i)
    assert rect is not None
    assert w.click_at(i, rect.center()) is True                    # the balloon, not the card
    assert w.last_tip == strings.PROGRESS_UNKNOWN_HELP_NOCOUNT and w.card_row is None
    other = next(j for j, it in enumerate(w.items()) if it.row and it.row.api_name != "S")
    assert w.mark_rect(other) is None


def test_concealed_secret_row_is_drawn_differently(qtbot):
    from guide2achieve.app.panel_data import PanelData
    from tests.helpers import rows3

    def shot(reveal):
        w = PanelWindow(FakeIcons(), open_url=lambda u: None)
        qtbot.addWidget(w)
        w.show_data(PanelData(10, "Test Game", rows3(), True))
        if reveal:
            w.reveal_all = True
            w._rebuild()
        w.resize(560, 700)
        w.show()
        return w.grab().toImage(), w

    concealed, w = shot(False)
    revealed, _ = shot(True)
    i = next(i for i, it in enumerate(w.items()) if it.row and it.row.api_name == "H")
    rect = w._list.visualRect(w._model.index(i)).translated(w._list.viewport().mapTo(w, w._list.viewport().rect().topLeft()))
    diff = sum(concealed.pixelColor(x, y) != revealed.pixelColor(x, y)
               for x in range(rect.left(), rect.left() + 80) for y in range(rect.top(), rect.bottom()))
    assert diff > 200                                     # frame and ? over the icon


def test_details_get_the_picture_when_it_arrives_later(qtbot, tmp_path):
    from PySide6.QtGui import QColor, QPixmap

    picture = QPixmap(48, 48)
    picture.fill(QColor("#ff0000"))
    picture.save(str(tmp_path / "g.png"))
    w = make(qtbot)
    row = next(i.row for i in w.items() if i.row and i.row.unlocked_at is not None)
    w.show_achievement(row.api_name)  # no picture yet: the trophy holds its place
    w._on_icon(row.icon, str(tmp_path / "g.png"))
    shown = w._card.icon.pixmap().toImage()
    assert shown.pixelColor(shown.width() // 2, shown.height() // 2).name() == "#ff0000"


def test_achievement_is_found_by_name_or_by_either_picture(qtbot):
    w = make(qtbot)
    row = next(i.row for i in w.items() if i.row)
    for key in (row.api_name, row.icon, row.icon_gray):
        w.close_card()
        w.show_achievement(key)
        assert w.card_row.api_name == row.api_name


def finished(**kw):
    from dataclasses import replace

    d = data()
    return replace(d, rows=[replace(r, unlocked_at=5) for r in d.rows], **kw)


def test_replay_button_only_on_finished_games(qtbot):
    w = make(qtbot)
    assert w._replay_button.isHidden()
    w.show_data(finished())
    assert not w._replay_button.isHidden()
    w.update_data(data())  # new achievements arrived
    assert w._replay_button.isHidden()
    w.show_data(finished())
    w.show_message("nothing")
    assert w._replay_button.isHidden()


def test_replay_by_the_button_or_the_platinum_row(qtbot):
    w, asked = make(qtbot), []
    w.replay_requested.connect(asked.append)
    game = finished()
    w.show_data(game)
    w._replay_button.click()
    w._index = next(i for i, it in enumerate(w.items()) if it.kind == "section" and it.tier.value == "platinum")
    w.handle_nav(NavAction.CONFIRM)  # how a controller reaches it
    assert asked == [game, game]
