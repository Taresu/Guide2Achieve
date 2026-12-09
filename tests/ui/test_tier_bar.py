from guide2achieve.core.panel_model import build_rows, panel_stats
from guide2achieve.core.tiers import Tier
from guide2achieve.ui.tier_bar import TierBar
from tests.helpers import d, rows3


def test_tooltip_per_segment(qtbot):
    bar = TierBar()
    qtbot.addWidget(bar)
    bar.resize(500, bar.sizeHint().height())
    bar.set_stats(panel_stats(rows3()))
    assert bar.tooltip_at(10).startswith("Bronze: 1 of 2")
    assert bar.tooltip_at(bar.bar_width() * 0.6).startswith("Silver: 0 of 1")
    assert bar.tooltip_at(bar.bar_width() * 0.95).startswith("Gold: 1 of 1")


def test_platinum_lit_only_when_mastered(qtbot):
    bar = TierBar()
    qtbot.addWidget(bar)
    bar.set_stats(panel_stats(rows3()))
    assert not bar.mastered
    done = build_rows([d("A", 0, "A")], {(1, 0): 5}, {"A": 50.0}, "english")
    bar.set_stats(panel_stats(done))
    assert bar.mastered
    bar.resize(500, bar.sizeHint().height())
    bar.grab()  # paints without error


def test_bar_has_no_legend_and_fits_its_height(qtbot):
    from guide2achieve.ui.tier_bar import TROPHY

    bar = TierBar()
    qtbot.addWidget(bar)
    bar.set_stats(panel_stats(rows3()))
    assert not hasattr(bar, "legend")          # the legend repeated the section titles
    assert bar.height() == TROPHY              # nada cortado embaixo


def test_remaining_track_is_neutral():
    from PySide6.QtGui import QColor

    from guide2achieve.ui.tier_bar import remaining_color

    for tier in (Tier.BRONZE, Tier.SILVER, Tier.GOLD):
        c = QColor(remaining_color(tier))
        assert c.hsvSaturation() < 60             # what is missing must not look "filled"
