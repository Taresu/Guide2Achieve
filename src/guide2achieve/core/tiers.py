"""Tipos de troféu e faixas de raridade derivados da % global (spec §5.4)."""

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
    ULTRA_RARE = "ultra_rare"
    VERY_RARE = "very_rare"
    RARE = "rare"
    COMMON = "common"

    @property
    def label(self) -> str:
        return strings.BAND_LABELS[self.name]


GOLD_BELOW = 10.0
SILVER_BELOW = 30.0
BANDS = ((5.0, RarityBand.ULTRA_RARE), (15.0, RarityBand.VERY_RARE), (50.0, RarityBand.RARE))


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
    return RarityBand.COMMON


def format_percent(percent: float) -> str:
    return f"{percent:.1f}".replace(".", ",") + "%"
