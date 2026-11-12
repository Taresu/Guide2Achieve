from guide2achieve.services.rarity import RarityCache

BODY = b'{"achievementpercentages":{"achievements":[{"name":"A","percent":"12.4"},{"name":"B","percent":"73.8"}]}}'
BODY2 = b'{"achievementpercentages":{"achievements":[{"name":"A","percent":"11.0"}]}}'


def test_parses_string_percent_and_caches(tmp_path):
    calls = []
    rc = RarityCache(tmp_path, get=lambda u: calls.append(u) or BODY, now=lambda: 0)
    assert rc.percentages(10) == {"A": 12.4, "B": 73.8}
    assert rc.percentages(10) == {"A": 12.4, "B": 73.8}
    assert len(calls) == 1 and "gameid=10" in calls[0]
    assert calls[0].startswith("https://api.steampowered.com/ISteamUserStats/GetGlobalAchievementPercentagesForApp/v2/")


def test_cache_survives_new_instance(tmp_path):
    RarityCache(tmp_path, get=lambda u: BODY, now=lambda: 0).percentages(10)
    def boom(u): raise AssertionError("não deveria buscar")
    assert RarityCache(tmp_path, get=boom, now=lambda: 100).percentages(10)["A"] == 12.4


def test_refetches_after_ttl(tmp_path):
    t = {"now": 0}; bodies = [BODY, BODY2]; calls = []
    rc = RarityCache(tmp_path, get=lambda u: calls.append(u) or bodies[len(calls) - 1], now=lambda: t["now"])
    rc.percentages(10); t["now"] = 86401
    assert rc.percentages(10) == {"A": 11.0} and len(calls) == 2


def test_fetch_failure_returns_empty_and_does_not_cache(tmp_path):
    def boom(u): raise OSError("offline")
    assert RarityCache(tmp_path, get=boom).percentages(10) == {}
    assert not any(p.is_file() for p in tmp_path.rglob("*"))


def test_failure_after_ttl_returns_stale(tmp_path):
    RarityCache(tmp_path, get=lambda u: BODY, now=lambda: 0).percentages(10)
    def boom(u): raise OSError("offline")
    assert RarityCache(tmp_path, get=boom, now=lambda: 10**6).percentages(10)["B"] == 73.8


def test_malformed_body_is_empty(tmp_path):
    assert RarityCache(tmp_path, get=lambda u: b"<html>", now=lambda: 0).percentages(10) == {}
