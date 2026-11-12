from PySide6.QtGui import QColor

from guide2achieve.core.tiers import Tier
from guide2achieve.ui.trophies import trophy_path, trophy_pixmap


def _avg_sat_of_metal(img):
    sats = []
    for y in range(0, img.height(), 3):
        for x in range(0, img.width(), 3):
            c = QColor(img.pixelColor(x, y))
            if c.alpha() > 200 and y < img.height() * 0.6:  # parte de cima = taça (metal)
                sats.append(c.hsvSaturation())
    return sum(sats) / len(sats)


def test_all_tiers_exist_and_load(qtbot):
    for tier in Tier:
        assert trophy_path(tier).is_file()
        pm = trophy_pixmap(tier, 32)
        assert not pm.isNull() and pm.width() == 32


def test_variants_are_recolored(qtbot):
    gold = trophy_pixmap(Tier.GOLD, 96).toImage()
    silver = trophy_pixmap(Tier.SILVER, 96).toImage()
    plat = trophy_pixmap(Tier.PLATINUM, 96).toImage()
    assert _avg_sat_of_metal(silver) < _avg_sat_of_metal(gold) * 0.4
    mid = QColor(plat.pixelColor(48, 30))
    assert 190 <= mid.hsvHue() <= 250  # platina azulada


def test_base_keeps_original_colors(qtbot):
    gold = trophy_pixmap(Tier.GOLD, 512).toImage()
    bronze = trophy_pixmap(Tier.BRONZE, 512).toImage()
    # pedestal azul-marinho (centro da base) igual nas duas variantes
    assert gold.pixelColor(256, 385) == bronze.pixelColor(256, 385)


def test_pixmap_cached(qtbot):
    assert trophy_pixmap(Tier.GOLD, 24).cacheKey() == trophy_pixmap(Tier.GOLD, 24).cacheKey()
