import pytest

from guide2achieve.app.compare import CompareFeed, parse_profile
from guide2achieve.services.steam_api import OwnedGame, Player, SchemaAchievement, SteamApiError
from tests.ui.sala.helpers import library

ME, ANA = "76561197960265733", "76561197960265799"


@pytest.mark.parametrize("text,expected", [
    (f"https://steamcommunity.com/profiles/{ANA}/", ("id", ANA)),
    (f"  {ANA} ", ("id", ANA)),
    ("steamcommunity.com/id/ana_banana?l=brazilian", ("vanity", "ana_banana")),
    ("ana_banana", ("vanity", "ana_banana")),
    ("https://steamcommunity.com/profiles/123", None),
    ("https://example.com/id/ana", None),
    ("a b", None), ("", None),
])
def test_parse_profile(text, expected):
    assert parse_profile(text) == expected


class Rarity:
    def percentages(self, appid):
        return {1: {"a": 90.0, "d": 4.0}, 99: {"X": 0.4, "Y": 60.0}}.get(appid, {})


class Api:
    def __init__(self):
        self.calls = []

    def resolve_vanity(self, name):
        if name == "nobody":
            raise SteamApiError("not_found")
        return ME if name == "me" else ANA

    def players(self, ids):
        return [Player(ids[0], "Ana", "", True, 0)]

    def owned_games(self, sid):
        return [OwnedGame(99, "Other", 900, 0), OwnedGame(1, "Almost", 60, 0), OwnedGame(2, "Started", 30, 0),
                OwnedGame(3, "Completo", 0, 0)]

    def player_achievements(self, appid, sid):
        assert sid == ANA
        self.calls.append(appid)
        if appid == 2:
            raise SteamApiError("profile_private", 403)
        return {1: {"a": 5, "b": None, "c": None, "d": 6}, 99: {"X": 7, "Y": None}}[appid]

    def schema(self, appid):
        self.calls.append(f"schema {appid}")
        return [SchemaAchievement("X", "Very Rare", "desc", True, "i.jpg", "g.jpg")]


def feed(target=("id", ANA)):
    api = Api()
    return CompareFeed(api, target, ME, library()[1], Rarity(), sleep=lambda s: None), api


def test_reads_common_games_first_and_names_only_the_rarest_of_others():
    f, api = feed(("vanity", "ana"))
    f.poll()
    list(f.details())
    assert api.calls == [1, 2, 99, "schema 99"]                       # never played: not asked
    d = f.snapshot()
    assert (d.player.name, d.done, d.total) == ("Ana", 3, 3) and not f.poll_due()
    assert {g.name: (g.unlocked, g.total) for g in d.games} == {"Almost": (2, 4), "Other": (1, 2)}
    assert d.unlocks[2] is None and d.owned == {1, 2, 3, 99}
    rows = {a.api_name: a for a in d.unlocked}
    assert rows["d"].name == "Nome d" and rows["X"].name == "Very Rare" and rows["X"].hidden
    list(f.details())
    assert api.calls == [1, 2, 99, "schema 99"]                       # nothing is read twice


@pytest.mark.parametrize("target,kind", [(("vanity", "nobody"), "not_found"), (("vanity", "me"), "self"), (("id", ME), "self")])
def test_profiles_that_cannot_be_compared(target, kind):
    with pytest.raises(SteamApiError) as e:
        feed(target)[0].poll()
    assert e.value.kind == kind
