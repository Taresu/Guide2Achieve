from pathlib import Path

from guide2achieve.core.detector import PlatinumEvent, UnlockEvent
from guide2achieve.core.presenter import TrophyNotification, build_platinum, build_summary, build_trophy, demo_notification
from guide2achieve.core.tiers import Tier


def test_trophy_silver_very_rare(defA):
    n = build_trophy(UnlockEvent(10, defA, "A", 1), {"A": 12.4}, "english", Path("/i.jpg"))
    assert (n.kind, n.headline, n.title) == ("trophy", "", "Elden Lord")
    assert n.tier is Tier.SILVER and n.detail == "Very rare · 12.4%"
    assert n.icon_path == Path("/i.jpg")


def test_trophy_gold_legendary(defA):
    n = build_trophy(UnlockEvent(10, defA, "A", 1), {"A": 0.8}, "english", None)
    assert n.tier is Tier.GOLD and n.detail == "Legendary · 0.8%"


def test_no_rarity_is_bronze_without_band(defA):
    n = build_trophy(UnlockEvent(10, defA, "A", 1), {}, "english", None)
    assert n.tier is Tier.BRONZE and n.detail == "Unknown rarity"  # the same words as the side panel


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


def test_demo_covers_every_tier_with_a_matching_rarity():
    demos = [demo_notification(t) for t in Tier]
    assert [(d.kind, d.tier) for d in demos] == [
        ("trophy", Tier.BRONZE), ("trophy", Tier.SILVER), ("trophy", Tier.GOLD), ("platinum", Tier.PLATINUM)]
    assert demos[2].detail == "Legendary · 0.8%"


def test_notification_knows_its_achievement(defA):
    n = build_trophy(UnlockEvent(10, defA, "A", 1), {}, "english", None)
    assert (n.appid, n.key) == (10, "A")
    p = build_platinum(PlatinumEvent(10, 3), "X", {})
    assert (p.appid, p.key) == (10, "")


def test_demo_points_to_the_achievement_of_its_picture():
    n = demo_notification(Tier.GOLD, Path("/cache/icons/440/abc.jpg"))
    assert (n.appid, n.key) == (440, "abc.jpg")
    assert demo_notification(Tier.GOLD).appid == 0


def test_notification_carries_the_percentage_for_its_bar():
    assert [demo_notification(t).percent for t in (Tier.BRONZE, Tier.SILVER, Tier.GOLD)] == [62.0, 12.4, 0.8]


def trophy(tier, percent=None, appid=10, key="A"):
    return TrophyNotification("trophy", "T", "", "", tier, None, appid, key, percent)


def test_summary_counts_by_tier_and_uses_the_highest():
    s = build_summary([trophy(Tier.BRONZE)] * 3 + [trophy(Tier.GOLD)] + [trophy(Tier.SILVER)] * 2)
    assert (s.kind, s.title, s.detail, s.tier) == ("summary", "+6 trophies", "1 Gold · 2 Silver · 3 Bronze", Tier.GOLD)
    assert s.icon_path is None and s.percent is None


def test_summary_leaves_out_tiers_nobody_got():
    assert build_summary([trophy(Tier.BRONZE)] * 4).detail == "4 Bronze"


def test_summary_opens_the_rarest_of_them():
    s = build_summary([trophy(Tier.BRONZE, 60.0, key="A"), trophy(Tier.GOLD, 2.0, 11, "B"), trophy(Tier.GOLD, 4.0, key="C"),
                       trophy(Tier.BRONZE, None, key="D")])
    assert (s.appid, s.key) == (11, "B")


def test_replayed_platinum_tells_when_it_was_earned():
    from guide2achieve.core.detector import PlatinumEvent
    from guide2achieve.core.presenter import build_platinum

    n = build_platinum(PlatinumEvent(10, 3), "Game", {}, won_at=1798818927, stay=20)
    assert n.detail.startswith("Earned on ") and "3/3 achievements" in n.detail and n.stay == 20
    live = build_platinum(PlatinumEvent(10, 3), "Game", {})
    assert live.detail == "3/3 achievements" and live.stay is None
