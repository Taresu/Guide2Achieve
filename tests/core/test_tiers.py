import pytest

from guide2achieve.core.tiers import RarityBand, Tier, band_for, format_percent, tier_for


@pytest.mark.parametrize("p,tier", [(9.99, Tier.GOLD), (10.0, Tier.SILVER), (29.9, Tier.SILVER),
                                    (30.0, Tier.BRONZE), (None, Tier.BRONZE)])
def test_tier_for(p, tier):
    assert tier_for(p) is tier


@pytest.mark.parametrize("p,band", [(4.9, RarityBand.ULTRA_RARE), (5.0, RarityBand.VERY_RARE),
                                    (14.9, RarityBand.VERY_RARE), (15.0, RarityBand.RARE),
                                    (50.0, RarityBand.COMMON), (None, None)])
def test_band_for(p, band):
    assert band_for(p) is band


def test_format_percent():
    assert format_percent(12.4) == "12.4%"
    assert format_percent(73.8) == "73.8%"
    assert format_percent(0.04) == "0.0%"


def test_labels_english():
    assert Tier.GOLD.label == "Gold" and Tier.SILVER.label == "Silver"
    assert Tier.BRONZE.label == "Bronze" and Tier.PLATINUM.label == "Platinum"
    assert RarityBand.VERY_RARE.label == "Very rare" and RarityBand.ULTRA_RARE.label == "Ultra rare"
    assert RarityBand.RARE.label == "Rare" and RarityBand.COMMON.label == "Common"
