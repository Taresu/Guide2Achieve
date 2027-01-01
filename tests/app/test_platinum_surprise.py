import pytest

from guide2achieve.app.platinum_surprise import OpenedGames, PlatinumSurprise, SeenPlatinums


def test_seen_platinums_survive_a_restart(tmp_path):
    path = tmp_path / "seen.json"
    s = SeenPlatinums(path)
    assert not s.has(10)
    s.mark(10)
    s.mark(10)
    assert SeenPlatinums(path).has(10) and not SeenPlatinums(path).has(11)


@pytest.mark.parametrize("text", ["{", '{"10": 1}', "5"])
def test_broken_file_is_ignored(tmp_path, text):
    path = tmp_path / "seen.json"
    path.write_text(text)
    assert not SeenPlatinums(path).has(10)


def test_seen_platinums_ignore_what_is_not_a_game(tmp_path):
    path = tmp_path / "seen.json"
    path.write_text('["x", true, 11]')
    s = SeenPlatinums(path)
    assert s.has(11) and not s.has(1)


def test_a_game_is_due_once_after_the_wait():
    g = OpenedGames(wait=30)
    assert g.update(set(), 0) == []
    assert g.update({10}, 5) == [] and g.update({10}, 34) == []
    assert g.update({10}, 35) == [10]
    assert g.update({10}, 100) == []


def test_a_game_closed_before_the_wait_starts_over():
    g = OpenedGames(wait=30)
    g.update(set(), 0)
    g.update({10}, 5)
    g.update(set(), 20)
    assert g.update({10}, 40) == [] and g.update({10}, 69) == []
    assert g.update({10}, 70) == [10]


def test_a_game_already_open_when_the_app_starts_is_left_alone():
    g = OpenedGames(wait=30)
    assert g.update({10}, 0) == [] and g.update({10}, 100) == []
    g.update(set(), 110)
    g.update({10}, 120)
    assert g.update({10}, 150) == [10]


def test_surprise_asks_for_the_opened_game(qtbot):
    running, due = [], []
    s = PlatinumSurprise(lambda: list(running), wait=0.1, every_ms=20)
    s.due.connect(due.append)
    s.start()
    qtbot.wait(80)
    running.append((10, 5))
    qtbot.waitUntil(lambda: due == [10], timeout=2000)
    qtbot.wait(150)
    s.stop()
    assert due == [10]


def test_surprise_rests_while_not_wanted(qtbot):
    asked, wanted = [], [False]
    s = PlatinumSurprise(lambda: asked.append(1) or [], wanted=lambda: wanted[0], every_ms=10)
    s.start()
    qtbot.wait(80)
    assert asked == []
    wanted[0] = True
    qtbot.waitUntil(lambda: bool(asked), timeout=2000)
    s.stop()


def test_surprise_survives_a_failed_look(qtbot):
    calls = []

    def running():
        calls.append(1)
        raise OSError("gone")
    s = PlatinumSurprise(running, every_ms=10)
    s.start()
    qtbot.waitUntil(lambda: len(calls) > 2, timeout=2000)
    s.stop()
