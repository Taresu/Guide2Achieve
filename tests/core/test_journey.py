from datetime import datetime
from pathlib import Path

from guide2achieve.core.journey import build_journey
from guide2achieve.core.panel_model import build_rows
from guide2achieve.steam.playtime import Sessions
from tests.helpers import d


def at(text):
    return int(datetime.fromisoformat(text).timestamp())


def rows(times, percents=None):
    defs = [d(n, i, f"Name {n}") for i, n in enumerate("ABCDE"[:len(times)])]
    return build_rows(defs, {(1, i): t for i, t in enumerate(times) if t is not None}, percents or {}, "english")


TIMES = [at("2026-06-24 23:00"), at("2026-07-01 10:00"), at("2027-01-01 09:00"), at("2026-08-01 10:00")]


def test_journey_of_a_game():
    j = build_journey(rows(TIMES, {"A": 50.0, "B": 2.0, "C": 9.0, "D": 4.0}), 3405,
                      Sessions(at("2025-08-04 10:00"), 32, None), lambda icon: Path(icon))
    assert (j.unlocked, j.minutes, j.days, j.launches) == (4, 3405, 192, 32)
    assert [(r.name, r.percent, r.icon) for r in j.rarest] == [
        ("Name B", 2.0, Path("B.jpg")), ("Name D", 4.0, Path("D.jpg")), ("Name C", 9.0, Path("C.jpg"))]
    assert j.first == ("Name A", TIMES[0]) and j.last == ("Name C", TIMES[2])


def test_openings_only_when_the_log_covers_the_whole_journey():
    late = Sessions(at("2026-07-10 10:00"), 7, None)
    assert build_journey(rows(TIMES), 10, late, lambda icon: None).launches is None


def test_what_is_unknown_is_left_out():
    j = build_journey(rows([0, 0]), None, None, lambda icon: None)  # unlocked, without a date
    assert (j.unlocked, j.minutes, j.days, j.launches, j.rarest, j.first, j.last) == (2, None, None, None, (), None, None)
    assert build_journey(rows([None, None]), 500, None, lambda icon: None) is None  # nothing unlocked


def test_one_sitting_is_one_day_with_no_first_and_last_when_alone():
    j = build_journey(rows([TIMES[0]]), 30, None, lambda icon: None)
    assert j.days == 1 and j.first is not None and j.last is None


def test_complete_only_with_every_achievement():
    from guide2achieve.core.journey import build_journey, is_complete
    from dataclasses import replace
    from tests.helpers import rows3

    won = [replace(r, unlocked_at=5) for r in rows3()]
    assert is_complete(won) and build_journey(won, None, None, lambda i: None).complete
    almost = [*won[:-1], replace(won[-1], unlocked_at=None)]
    assert not is_complete(almost) and not build_journey(almost, None, None, lambda i: None).complete
    assert not is_complete([])
