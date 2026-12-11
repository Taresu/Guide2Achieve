import pytest

from guide2achieve.steam.userstats import (
    UserStatsError, load_stat_values, load_unlocks, parse_userstats_name, userstats_path,
)


def test_bits_and_times(make_userstats):
    p = make_userstats(5, 10, {1: {"data": 0b101, "times": {0: 111, 2: 222}}})
    assert load_unlocks(p) == {(1, 0): 111, (1, 2): 222}


def test_bit_without_time_is_zero(make_userstats):
    p = make_userstats(5, 10, {1: {"data": 0b10, "times": {}}})
    assert load_unlocks(p) == {(1, 1): 0}


def test_bit31_negative_int32(make_userstats):
    p = make_userstats(5, 10, {1: {"data": -2147483647, "times": {31: 9}}})  # 0x80000001
    assert load_unlocks(p) == {(1, 0): 0, (1, 31): 9}


def test_multiple_blocks(make_userstats):
    p = make_userstats(5, 10, {1: {"data": 1, "times": {0: 5}}, 16: {"data": 0b11, "times": {0: 6, 1: 7}}})
    assert load_unlocks(p) == {(1, 0): 5, (16, 0): 6, (16, 1): 7}


def test_corrupt_raises(tmp_path):
    p = tmp_path / "UserGameStats_5_10.bin"
    p.write_bytes(b"\x00garbage")
    with pytest.raises(UserStatsError):
        load_unlocks(p)


def test_missing_raises(tmp_path):
    with pytest.raises(UserStatsError):
        load_unlocks(tmp_path / "UserGameStats_5_10.bin")


def test_parse_name():
    assert parse_userstats_name("UserGameStats_158724097_1454400.bin") == (158724097, 1454400)
    assert parse_userstats_name("UserGameStatsSchema_1454400.bin") is None


def test_userstats_path(tmp_path):
    assert userstats_path(tmp_path, 5, 10) == tmp_path / "UserGameStats_5_10.bin"


def test_malformed_achievement_times_raises_userstats_error(tmp_path):
    import vdf

    p = tmp_path / "UserGameStats_5_10.bin"
    p.write_bytes(vdf.binary_dumps({"cache": {"1": {"data": 1, "AchievementTimes": "oops"}}}))
    with pytest.raises(UserStatsError):
        load_unlocks(p)
    p.write_bytes(vdf.binary_dumps({"cache": {"1": {"data": 1, "AchievementTimes": {"0": "abc"}}}}))
    with pytest.raises(UserStatsError):
        load_unlocks(p)


def test_stat_values_are_read(make_userstats):
    p = make_userstats(1, 10, {5: {"data": 37}, 6: {"data": 2.5}})
    assert load_stat_values(p) == {5: 37.0, 6: 2.5}


def test_stat_values_truncated_file_raises(tmp_path):
    p = tmp_path / "UserGameStats_1_10.bin"
    p.write_bytes(b"\x00\x01")
    with pytest.raises(UserStatsError):
        load_stat_values(p)
