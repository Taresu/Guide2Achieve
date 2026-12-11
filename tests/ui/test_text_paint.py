from PySide6.QtGui import QFont, QFontMetrics

from guide2achieve.ui.text_paint import counter_parts, desc_html, layout_parts


def test_counter_parts_make_the_question_mark_bold():
    assert counter_parts("?/300") == [("?", True), ("/300", False)]
    assert counter_parts("37/100") == [("37/100", False)]
    assert counter_parts("") == []


def test_layout_parts_elides_and_keeps_bold_flags(qtbot):
    f, b = QFont(), QFont()
    b.setBold(True)
    parts = [("Have ", False), ("1,000,000,000", True), (" coins in one single long ascension", False)]
    full = layout_parts(parts, f, b, 10_000)
    assert [(t, bold) for t, bold, _ in full] == [(t, bold) for t, bold in parts]
    assert full[1][2] == QFontMetrics(f).horizontalAdvance("Have ")
    short = layout_parts(parts, f, b, 120)
    assert short[-1][0].endswith("…")
    end = short[-1][2] + QFontMetrics(b if short[-1][1] else f).horizontalAdvance(short[-1][0])
    assert end <= 120


def test_desc_html_bolds_the_amount_and_escapes():
    assert desc_html("Have 1,000 coins & gems") == "Have <b>1,000</b> coins &amp; gems"
    assert desc_html("Find every room") == "Find every room"


def test_counter_fonts_keep_the_number_close_to_the_question_mark(qtbot):
    from guide2achieve.ui.text_paint import counter_fonts

    font, mark = counter_fonts()
    assert font.pixelSize() == 13 and mark.pixelSize() == 15 and mark.bold()


def test_rarity_color_goes_from_red_to_green(qtbot):
    from guide2achieve.ui.text_paint import rarity_color

    hues = [rarity_color(p).hslHue() for p in (0.0, 1.0, 10.0, 50.0, 100.0)]
    assert hues[0] == 0 and hues[-1] == 120
    assert hues == sorted(hues) and len(set(hues)) == 5          # every step is a different color
    assert 40 <= rarity_color(10.0).hslHue() <= 70                 # 10%: around yellow
    assert rarity_color(150.0).hslHue() == 120 and rarity_color(-1).hslHue() == 0


def test_card_meta_colors_the_percentage(qtbot):
    from guide2achieve.app.panel_data import PanelData
    from guide2achieve.ui.panel import PanelWindow
    from guide2achieve.ui.text_paint import rarity_color
    from tests.helpers import FakeIcons, rows3

    w = PanelWindow(FakeIcons(), open_url=lambda u: None)
    qtbot.addWidget(w)
    rows = rows3()
    w.show_data(PanelData(10, "Test Game", rows, True))
    row = next(r for r in rows if r.percent is not None)
    w.open_card(row)
    assert rarity_color(row.percent).name() in w._card.meta.text()
