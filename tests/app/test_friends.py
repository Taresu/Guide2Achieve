import pytest

from guide2achieve.app.feed_worker import FeedWorker
from guide2achieve.app.friends import FriendsFeed, popular_games
from guide2achieve.services.steam_api import Player, RecentGame, SteamApiError


class Api:
    """Ana plays Hades; Bia is online with private details; Caio is offline."""

    def __init__(self):
        self.calls = []
        self.playing = {"1": (10, "Hades")}
        self.fail = None

    def friend_ids(self):
        self.calls.append("list")
        if self.fail:
            raise SteamApiError(self.fail, 401)
        return ["1", "2", "3"]

    def players(self, ids):
        self.calls.append("players")
        names = {"1": ("Ana", True), "2": ("Bia", True), "3": ("Caio", False)}
        return [Player(i, names[i][0], "", names[i][1], 50, *self.playing.get(i, (0, ""))) for i in ids]

    def recently_played(self, sid):
        self.calls.append(f"recent {sid}")
        return {"1": [RecentGame(10, "Hades", 60), RecentGame(20, "Hue", 300)], "2": None,
                "3": [RecentGame(10, "Hades", 30)]}[sid]

    def player_achievements(self, appid, sid=None):
        self.calls.append(f"ach {sid} {appid}")
        if appid == 20:
            return {"a": 5, "b": 6}
        if sid == "3":
            raise SteamApiError("profile_private", 403)
        return {"a": 5, "b": None}


class Clock:
    now = 1000.0

    def __call__(self):
        return self.now


@pytest.fixture
def feed():
    api, clock = Api(), Clock()
    f = FriendsFeed(api, clock=clock, sleep=lambda s: None)
    return f, api, clock


def test_groups_progress_and_privacy(feed):
    f, api, _clock = feed
    f.poll()
    list(f.details())
    data = f.snapshot()
    assert [[x.name for x in g] for g in (data.playing(), data.online(), data.offline())] == [["Ana"], ["Bia"], ["Caio"]]
    ana, bia, caio = data.friends
    assert (ana.playing.name, ana.playing.unlocked, ana.playing.total) == ("Hades", 1, 2)
    assert [g.name for g in ana.games] == ["Hue", "Hades"] and ana.games[0].complete   # most played first
    assert bia.private and not bia.games
    assert not caio.private and caio.games[0].unlocked is None
    assert [(g.name, g.friends, g.minutes) for g in popular_games(data.friends, 5)] == [("Hades", 2, 90), ("Hue", 1, 300)]


def test_nothing_is_read_twice_while_fresh(feed):
    f, api, clock = feed
    f.poll()
    list(f.details())
    api.calls.clear()
    clock.now += 60
    f.poll()
    list(f.details())
    assert api.calls == ["players"]
    clock.now += 11 * 60
    f.poll()
    list(f.details())
    assert api.calls == ["players", "players", "ach 1 10"]                              # only the open game


def test_session_time_is_honest_about_what_was_seen(feed):
    f, api, clock = feed
    f.poll()
    start = clock.now
    api.playing["3"] = (20, "Hue")
    clock.now += 60
    f.poll()
    by = {x.name: x for x in f.snapshot().friends}
    assert by["Ana"].since == start and not by["Ana"].exact                               # was already open
    assert by["Caio"].since == start + 60 and by["Caio"].exact                            # seen being opened
    clock.now += 3600                                                                     # page closed meanwhile
    f.poll()
    by = {x.name: x for x in f.snapshot().friends}
    assert by["Ana"].since == clock.now and not by["Ana"].exact and not by["Caio"].exact


def test_worker_reports_failures_and_stops(feed, qtbot):
    f, api, _clock = feed
    w = FeedWorker()
    with qtbot.waitSignal(w.updated, timeout=3000, check_params_cb=lambda d: not d.loading):
        w.start(f)
    w.stop()
    assert not w.is_running()
    api.fail = "friends_private"
    with qtbot.waitSignal(w.failed, timeout=3000, check_params_cb=lambda k: k == "friends_private"):
        w.start(FriendsFeed(api, sleep=lambda s: None))
    w.stop()
