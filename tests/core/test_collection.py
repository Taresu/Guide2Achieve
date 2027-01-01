from guide2achieve.core.collection import (
    BANDS, closest_to_platinum, current_game, easiest_overall, easiest_to_platinum, in_bands, latest_unlocked,
    next_by_game, platinum_in_reach, profile_stats, rarest_unlocked, rarest_varied, unlocked_since,
)
from guide2achieve.core.tiers import Tier
from guide2achieve.services.library_db import AchRow, GameRow
from tests.ui.sala.helpers import ach, game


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


def test_current_game_counts_an_unlock_as_playing():
    from dataclasses import replace

    games = [game(1, 3, 1, last=100), game(2, 3, 1, last=50), game(3, 1, 1, last=900), game(4, 2, 0)]
    achs = [ach(1, "a", 90.0, 10), ach(1, "b", 5.0), ach(1, "c", 40.0),
            ach(2, "d", 90.0, 200), ach(2, "e", 80.0), ach(2, "f", 10.0), ach(3, "g", 1.0, 900)]
    c = current_game(games, achs)                              # 3 is complete, 4 was never played
    assert c.game.appid == 2 and [a.api_name for a in c.easiest] == ["e", "f"]
    achs[4] = replace(achs[4], hidden=True)
    assert [a.api_name for a in current_game(games, achs).easiest] == ["f", "e"]
    assert current_game([games[2], games[3]], achs) is None


def test_platinum_in_reach_explains_itself():
    games = [game(1, 100, 90), game(2, 4, 2), game(3, 2, 1)]
    achs = [ach(1, f"m{i}", 50.0) for i in range(10)] + [ach(2, "x", 60.0), ach(2, "y", 30.0), ach(3, "z", None)]
    out = platinum_in_reach(games, achs, 6)
    assert [(r.game.appid, r.missing, r.hardest) for r in out][0] == (2, 2, 30.0)   # 50% done beats 90% with 10 left
    assert next(r for r in out if r.game.appid == 3).hardest is None


def test_recent_and_varied_rarest():
    achs = [ach(1, "a", 1.0, 10), ach(1, "b", 2.0, 20), ach(1, "c", 3.0, 30), ach(2, "d", 4.0, 5), ach(2, "e", 0.1), ach(3, "f", 9.0, 0)]
    assert [a.api_name for a in rarest_varied(achs, 3)] == ["a", "b", "d"]
    assert [a.api_name for a in latest_unlocked(achs, 2)] == ["c", "b"]
    assert unlocked_since(achs, 20) == 2


def _won():
    from tests.ui.sala.helpers import ach

    return [ach(1, "a", 3.0, 100, "Zeta"), ach(1, "b", 0.5, 200, "Zeta"), ach(2, "c", 1.0, 900, "Alpha"),
            ach(2, "d", 2.0, None, "Alpha"), ach(3, "e", 20.0, 950, "Beta"), ach(4, "f", None, 5, "Nodata")]


def test_trophies_are_grouped_by_game_with_the_rarest_first():
    from guide2achieve.core.collection import trophies_by_game
    from guide2achieve.core.tiers import Tier

    got = trophies_by_game(_won(), Tier.GOLD)
    assert [(g.appid, g.game, [a.api_name for a in g.rows]) for g in got] == [(1, "Zeta", ["b", "a"]), (2, "Alpha", ["c"])]
    assert [a.api_name for g in trophies_by_game(_won(), Tier.BRONZE) for a in g.rows] == ["f"]  # unknown rarity


def test_trophies_by_game_orders():
    from guide2achieve.core.collection import trophies_by_game
    from guide2achieve.core.tiers import Tier

    assert [g.game for g in trophies_by_game(_won(), Tier.GOLD, "name")] == ["Alpha", "Zeta"]
    assert [g.game for g in trophies_by_game(_won(), Tier.GOLD, "date")] == ["Alpha", "Zeta"]
    assert [a.api_name for a in trophies_by_game(_won(), Tier.GOLD, "date")[1].rows] == ["b", "a"]


def test_trophies_by_game_search_finds_games_and_achievements():
    from guide2achieve.core.collection import trophies_by_game
    from guide2achieve.core.tiers import Tier

    assert [len(g.rows) for g in trophies_by_game(_won(), Tier.GOLD, query="zét")] == [2]   # the whole game
    assert [[a.api_name for a in g.rows] for g in trophies_by_game(_won(), Tier.GOLD, query="nome a")] == [["a"]]
    assert trophies_by_game(_won(), Tier.GOLD, query="nothing") == []
