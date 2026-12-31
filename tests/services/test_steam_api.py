import pytest

from guide2achieve.services.http import HttpError
from guide2achieve.services.steam_api import (
    OwnedGame, Profile, SchemaAchievement, SteamApi, SteamApiError,
)

OWNED = (b'{"response":{"game_count":2,"games":[{"appid":10,"name":"A","playtime_forever":30,'
         b'"rtime_last_played":1700},{"appid":20,"name":"B","playtime_forever":0}]}}')


def test_owned_games_parses():
    urls = []
    api = SteamApi("SECRETKEY", 7656, get=lambda u: urls.append(u) or OWNED)
    assert api.owned_games() == [OwnedGame(10, "A", 30, 1700), OwnedGame(20, "B", 0, 0)]
    assert "include_appinfo=1" in urls[0] and "include_played_free_games=1" in urls[0]
    assert "steamid=7656" in urls[0]


def test_invalid_key_raises_without_leaking_key():
    def get(u):
        raise HttpError(403, b"<html>Forbidden</html>")
    with pytest.raises(SteamApiError) as e:
        SteamApi("SECRETKEY", 1, get=get).owned_games()
    assert e.value.kind == "invalid_key"
    assert "SECRETKEY" not in str(e.value) and "SECRETKEY" not in repr(e.value)


def test_private_profile_raises_profile_private():
    body = b'{"playerstats":{"error":"Profile is not public","success":false}}'
    def get(u):
        raise HttpError(403, body)
    with pytest.raises(SteamApiError) as e:
        SteamApi("K", 1, get=get).player_achievements(10)
    assert e.value.kind == "profile_private"


def test_owned_games_empty_response_means_private():
    with pytest.raises(SteamApiError) as e:
        SteamApi("K", 1, get=lambda u: b'{"response":{}}').owned_games()
    assert e.value.kind == "profile_private"


def test_schema_and_player_achievements():
    schema = (b'{"game":{"availableGameStats":{"achievements":[{"name":"A1","displayName":"One",'
              b'"description":"d","hidden":1,"icon":"https://x/apps/10/abc.jpg","icongray":"https://x/apps/10/def.jpg"}]}}}')
    player = (b'{"playerstats":{"success":true,"achievements":[{"apiname":"A1","achieved":1,"unlocktime":99},'
              b'{"apiname":"A2","achieved":0,"unlocktime":0},{"apiname":"A3","achieved":1,"unlocktime":0}]}}')
    urls = []
    api = SteamApi("K", 1, lang="brazilian", get=lambda u: urls.append(u) or (schema if "Schema" in u else player))
    assert api.schema(10) == [SchemaAchievement("A1", "One", "d", True, "abc.jpg", "def.jpg")]
    assert api.player_achievements(10) == {"A1": 99, "A2": None, "A3": 0}
    assert all("l=brazilian" in u for u in urls)


def test_schema_without_achievements_is_empty():
    assert SteamApi("K", 1, get=lambda u: b'{"game":{}}').schema(10) == []


def test_profile():
    body = b'{"response":{"players":[{"steamid":"7656","personaname":"Fire","avatarfull":"https://a/x.jpg"}]}}'
    assert SteamApi("K", 7656, get=lambda u: body).profile() == Profile(7656, "Fire", "https://a/x.jpg")


@pytest.mark.parametrize("exc,kind", [
    (HttpError(400, b'{"playerstats":{"error":"Requested app has no stats","success":false}}'), "no_stats"),
    (HttpError(429, b""), "rate_limited"),
    (HttpError(502, b""), "server"),
    (OSError("down"), "network"),
])
def test_error_kinds(exc, kind):
    def get(u):
        raise exc
    with pytest.raises(SteamApiError) as e:
        SteamApi("K", 1, get=get).player_achievements(10)
    assert e.value.kind == kind


def test_schema_403_with_empty_game_means_no_achievements():
    # seen in real life: betas/playtests/delisted games → 403 {"game":{}}
    def get(u):
        raise HttpError(403, b'{"game":{}}')
    assert SteamApi("K", 1, get=get).schema(1271140) == []


def test_friends_read_only_what_the_app_uses():
    def get(url):
        assert "SECRETKEY" in url
        if "GetFriendList" in url:
            return b'{"friendslist":{"friends":[{"steamid":"7","relationship":"friend"}]}}'
        if "GetPlayerSummaries" in url:
            assert "steamids=7%2C8" in url
            return (b'{"response":{"players":[{"steamid":"7","personaname":"Ana","avatarfull":"u","personastate":3,'
                    b'"lastlogoff":9,"gameid":"10","gameextrainfo":"Hades","realname":"Private","loccountrycode":"BR"},'
                    b'{"steamid":"8","personaname":"Bia","personastate":0,"gameid":"12345678901234567",'
                    b'"gameextrainfo":"Emulator"}]}}')
        if "steamid=8" in url:
            return b'{"response":{}}'
        return b'{"response":{"total_count":1,"games":[{"appid":10,"name":"Hades","playtime_2weeks":90,"img_icon_url":"abc"}]}}'

    api = SteamApi("SECRETKEY", 1, get=get)
    assert api.friend_ids() == ["7"]
    ana, bia = api.players(["7", "8"])
    assert (ana.name, ana.online, ana.appid, ana.game) == ("Ana", True, 10, "Hades")
    assert (bia.online, bia.appid, bia.game) == (False, 0, "Emulator")          # not a Steam app
    assert "Private" not in repr(ana) and "BR" not in repr(ana)
    assert [(g.name, g.minutes, g.icon) for g in api.recently_played("7")] == [("Hades", 90, "abc.jpg")]
    assert api.recently_played("8") is None                                      # details not visible


def test_private_friends_list_is_not_an_invalid_key():
    def get(u):
        raise HttpError(401, b"Unauthorized")
    with pytest.raises(SteamApiError) as e:
        SteamApi("K", 1, get=get).friend_ids()
    assert e.value.kind == "friends_private"


def test_resolve_custom_profile_address():
    api = SteamApi("K", 1, get=lambda u: b'{"response":{"steamid":"7","success":1}}')
    assert api.resolve_vanity("ana") == "7"
    with pytest.raises(SteamApiError) as e:
        SteamApi("K", 1, get=lambda u: b'{"response":{"success":42,"message":"No match"}}').resolve_vanity("x")
    assert e.value.kind == "not_found"
