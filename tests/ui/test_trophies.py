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


def test_small_assets_are_selected_for_all_tiers(qtbot):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QPixmap

    for tier in Tier:
        path = trophy_path(tier)
        small = path.with_name(path.stem + "_small.png")
        assert small.is_file()
        expected = QPixmap(str(small)).scaled(44, 44, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        assert trophy_pixmap(tier, 44).toImage() == expected.toImage()


def test_pixmap_cached(qtbot):
    assert trophy_pixmap(Tier.GOLD, 24).cacheKey() == trophy_pixmap(Tier.GOLD, 24).cacheKey()


def test_platinum_uses_dedicated_small_asset(qtbot):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QPixmap
    small = trophy_path(Tier.PLATINUM).with_name("platinum_small.png")
    assert small.is_file()
    expected = QPixmap(str(small)).scaled(44, 44, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    assert trophy_pixmap(Tier.PLATINUM, 44).toImage() == expected.toImage()
