"""Trophy tiers and rarity bands derived from the global %."""

from __future__ import annotations

from enum import Enum

from guide2achieve import strings


class Tier(Enum):
    BRONZE = "bronze"
    SILVER = "silver"
    GOLD = "gold"
    PLATINUM = "platinum"

    @property
    def label(self) -> str:
        return strings.TIER_LABELS[self.name]


class RarityBand(Enum):
    LEGENDARY = "legendary"
    ULTRA_RARE = "ultra_rare"
    VERY_RARE = "very_rare"
    RARE = "rare"
    UNCOMMON = "uncommon"
    COMMON = "common"
    VERY_COMMON = "very_common"
    NEAR_UNIVERSAL = "near_universal"

    @property
    def label(self) -> str:
        return strings.BAND_LABELS[self.name]

    @property
    def filter_label(self) -> str:
        lower = 0.0
        for upper, band in BANDS:
            if band is self:
                bounds = f"< {upper:g}%" if lower == 0 else f"≥ {lower:g}% · < {upper:g}%"
                return f"{self.label} ({bounds})"
            lower = upper
        return f"{self.label} (≥ {lower:g}% · ≤ 100%)"

    @property
    def midpoint(self) -> float:
        lower = 0.0
        for upper, band in BANDS:
            if band is self:
                return (lower + upper) / 2
            lower = upper
        return (lower + 100) / 2


GOLD_BELOW = 10.0
SILVER_BELOW = 30.0
BANDS = ((1.0, RarityBand.LEGENDARY), (5.0, RarityBand.ULTRA_RARE),
         (15.0, RarityBand.VERY_RARE), (30.0, RarityBand.RARE),
         (50.0, RarityBand.UNCOMMON), (75.0, RarityBand.COMMON),
         (90.0, RarityBand.VERY_COMMON))


def tier_for(percent: float | None) -> Tier:
    if percent is None:
        return Tier.BRONZE
    if percent < GOLD_BELOW:
        return Tier.GOLD
    if percent < SILVER_BELOW:
        return Tier.SILVER
    return Tier.BRONZE


def band_for(percent: float | None) -> RarityBand | None:
    if percent is None:
        return None
    for limit, band in BANDS:
        if percent < limit:
            return band
    return RarityBand.NEAR_UNIVERSAL


def format_percent(percent: float) -> str:
    return strings.decimal(f"{percent:.1f}") + "%"
