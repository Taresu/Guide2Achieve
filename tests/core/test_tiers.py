import pytest

from guide2achieve.core.tiers import RarityBand, Tier, band_for, format_percent, tier_for


@pytest.mark.parametrize("p,tier", [(9.99, Tier.GOLD), (10.0, Tier.SILVER), (29.9, Tier.SILVER),
                                    (30.0, Tier.BRONZE), (None, Tier.BRONZE)])
def test_tier_for(p, tier):
    assert tier_for(p) is tier


@pytest.mark.parametrize("p,band", [(0.0, RarityBand.LEGENDARY), (0.99, RarityBand.LEGENDARY),
                                    (1.0, RarityBand.ULTRA_RARE), (4.99, RarityBand.ULTRA_RARE),
                                    (5.0, RarityBand.VERY_RARE), (14.99, RarityBand.VERY_RARE),
                                    (15.0, RarityBand.RARE), (29.99, RarityBand.RARE),
                                    (30.0, RarityBand.UNCOMMON), (49.99, RarityBand.UNCOMMON),
                                    (50.0, RarityBand.COMMON), (74.99, RarityBand.COMMON),
                                    (75.0, RarityBand.VERY_COMMON), (89.99, RarityBand.VERY_COMMON),
                                    (90.0, RarityBand.NEAR_UNIVERSAL), (100.0, RarityBand.NEAR_UNIVERSAL),
                                    (None, None)])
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


def test_filter_labels_make_boundaries_explicit():
    assert RarityBand.LEGENDARY.filter_label == "Legendary (< 1%)"
    assert RarityBand.ULTRA_RARE.filter_label == "Ultra rare (≥ 1% · < 5%)"
    assert RarityBand.NEAR_UNIVERSAL.filter_label == "Almost universal (≥ 90% · ≤ 100%)"
    assert RarityBand.LEGENDARY.midpoint == 0.5
    assert RarityBand.ULTRA_RARE.midpoint == 3.0
    assert RarityBand.NEAR_UNIVERSAL.midpoint == 95.0
