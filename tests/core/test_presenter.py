from pathlib import Path

from guide2achieve.core.detector import PlatinumEvent, UnlockEvent
from guide2achieve.core.presenter import build_platinum, build_trophy
from guide2achieve.core.tiers import Tier


def test_trophy_silver_very_rare(defA):
    n = build_trophy(UnlockEvent(10, defA, "A", 1), {"A": 12.4}, "english", Path("/i.jpg"))
    assert (n.kind, n.headline, n.title) == ("trophy", "You earned a trophy", "Elden Lord")
    assert n.tier is Tier.SILVER and n.detail == "Silver · Very rare · 12.4%"
    assert n.icon_path == Path("/i.jpg")


def test_trophy_gold_ultra_rare(defA):
    n = build_trophy(UnlockEvent(10, defA, "A", 1), {"A": 0.8}, "english", None)
    assert n.tier is Tier.GOLD and n.detail == "Gold · Ultra rare · 0.8%"


def test_no_rarity_is_bronze_without_band(defA):
    n = build_trophy(UnlockEvent(10, defA, "A", 1), {}, "english", None)
    assert n.tier is Tier.BRONZE and n.detail == "Bronze"


def test_missing_schema_uses_api_name():
    n = build_trophy(UnlockEvent(10, None, "1_3", 1), {}, "english", None)
    assert n.title == "1_3"


def test_platinum():
    n = build_platinum(PlatinumEvent(10, 42), "Elden Ring", {"A": 12.4, "B": 4.1})
    assert (n.kind, n.title, n.tier) == ("platinum", "PLATINUM", Tier.PLATINUM)
    assert n.headline == "Elden Ring"
    assert n.detail == "42/42 achievements · You're among the 4.1% who completed it"


def test_platinum_without_rarity():
    assert build_platinum(PlatinumEvent(10, 3), "X", {}).detail == "3/3 achievements"


def test_trophy_includes_short_description(defA):
    n = build_trophy(UnlockEvent(10, defA, "A", 1), {}, "english", None)
    assert n.description == "D"  # desc do schema (fixture defA)


def test_hidden_achievement_description_shown_once_unlocked():
    from guide2achieve.steam.schema import AchievementDef

    secret = AchievementDef("S", 1, 0, {"english": "Segredo"}, {"english": "Talk to the king"}, True, "", "")
    assert build_trophy(UnlockEvent(10, secret, "S", 1), {}, "english", None).description == "Talk to the king"


def test_missing_schema_has_empty_description():
    assert build_trophy(UnlockEvent(10, None, "1_3", 1), {}, "english", None).description == ""
