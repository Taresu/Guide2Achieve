from guide2achieve.core.collection import (
    BANDS, closest_to_platinum, easiest_overall, easiest_to_platinum, in_bands, next_by_game,
    profile_stats, rarest_unlocked,
)
from guide2achieve.core.tiers import Tier
from guide2achieve.services.library_db import AchRow, GameRow


def g(appid, total, unlocked, by_tier=None, name=None):
    return GameRow(appid, name or f"G{appid}", 0, 0, total > 0, total, unlocked,
                   by_tier or {Tier.BRONZE: (unlocked, total), Tier.SILVER: (0, 0), Tier.GOLD: (0, 0)})


def a(appid, api, pct, unlocked_at=None):
    return AchRow(appid, f"G{appid}", api, api, "", False, "", "", pct, unlocked_at)


def test_hunter_level():
    s = profile_stats([g(1, 4, 4, by_tier={Tier.BRONZE: (2, 2), Tier.SILVER: (0, 0), Tier.GOLD: (2, 2)})])
    assert (s.points, s.level, s.platinums) == (510, 4, 1) and 0 <= s.level_progress < 1
    assert s.by_tier[Tier.BRONZE] == 2 and s.by_tier[Tier.GOLD] == 2
    assert profile_stats([]).level == 0


def test_closest_and_easiest():
    games = [g(1, 10, 9), g(2, 10, 5), g(3, 4, 4), g(4, 3, 0)]
    achs = [a(1, "x", 2.0)] + [a(2, f"y{i}", 80.0) for i in range(5)]
    assert [x.appid for x in closest_to_platinum(games)] == [1, 2]
    easy = easiest_to_platinum(games, achs)
    assert [x[0].appid for x in easy] == [2, 1] and easy[0][1] < easy[1][1]


def test_rarest_unlocked():
    achs = [a(1, "x", 5.0, 10), a(1, "y", 1.0, 11), a(1, "z", 0.5), a(1, "w", None, 12)]
    assert [x.api_name for x in rarest_unlocked(achs)] == ["y", "x"]


def test_next_by_game_picks_most_common_pending_and_respects_hidden():
    games = [g(1, 3, 2), g(2, 3, 1)]
    achs = [a(1, "p", 10.0), a(1, "q", 60.0), a(2, "r", 30.0)]
    assert [(gm.appid, x.api_name) for gm, x in next_by_game(games, achs, set())] == [(1, "q"), (2, "r")]
    assert [gm.appid for gm, _ in next_by_game(games, achs, {1})] == [2]


def test_easiest_overall_started_only_and_none_last():
    games = [g(1, 3, 1), g(2, 2, 0)]
    achs = [a(1, "a", 20.0), a(1, "b", None), a(2, "c", 90.0), a(1, "d", 70.0, 5)]
    assert [x.api_name for x in easiest_overall(games, achs)] == ["a", "b"]
    assert [x.api_name for x in easiest_overall(games, achs, started_only=False)] == ["c", "a", "b"]
    assert [x.api_name for x in easiest_overall(games, achs, started_only=False, hidden={2})] == ["a", "b"]


def test_bands_edges():
    assert len(BANDS) == 12 and BANDS[0][0] == "75–100%" and BANDS[-1][0] == "0–0,1%"
    assert in_bands(a(1, "x", 75.0), {"75–100%"}) and in_bands(a(1, "x", 100.0), {"75–100%"})
    assert not in_bands(a(1, "x", 74.99), {"75–100%"}) and in_bands(a(1, "x", 0.05), {"0–0,1%"})
    assert in_bands(a(1, "x", None), set()) and not in_bands(a(1, "x", None), {"0–0,1%"})
    assert in_bands(a(1, "x", 12.0), {"10–15%", "0–0,1%"})
