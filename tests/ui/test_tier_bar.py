from guide2achieve.core.panel_model import build_rows, panel_stats
from guide2achieve.core.tiers import Tier
from guide2achieve.ui.tier_bar import TierBar
from tests.helpers import d, rows3


def test_tooltip_per_segment(qtbot):
    bar = TierBar()
    qtbot.addWidget(bar)
    bar.resize(500, bar.sizeHint().height())
    bar.set_stats(panel_stats(rows3()))
    assert bar.tooltip_at(10).startswith("Bronze: 1 de 2")
    assert bar.tooltip_at(bar.bar_width() * 0.6).startswith("Prata: 0 de 1")
    assert bar.tooltip_at(bar.bar_width() * 0.95).startswith("Ouro: 1 de 1")


def test_platinum_lit_only_when_mastered(qtbot):
    bar = TierBar()
    qtbot.addWidget(bar)
    bar.set_stats(panel_stats(rows3()))
    assert not bar.mastered
    done = build_rows([d("A", 0, "A")], {(1, 0): 5}, {"A": 50.0}, "english")
    bar.set_stats(panel_stats(done))
    assert bar.mastered
    bar.resize(500, bar.sizeHint().height())
    bar.grab()  # pinta sem erro


def test_legend_texts(qtbot):
    bar = TierBar()
    qtbot.addWidget(bar)
    bar.set_stats(panel_stats(rows3()))
    assert bar.legend() == [(Tier.BRONZE, "1/2"), (Tier.SILVER, "0/1"), (Tier.GOLD, "1/1")]
