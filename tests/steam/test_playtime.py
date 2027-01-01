from datetime import datetime

from guide2achieve.steam.playtime import Sessions, game_sessions, playtime_minutes


def ts(text):
    return int(datetime.fromisoformat(text).timestamp())


def log(root, *lines, name="gameprocess_log.txt"):
    (root / "logs").mkdir(exist_ok=True)
    (root / "logs" / name).write_text("\n".join(lines) + "\n", encoding="utf-8")


def config(root, playtime="3405", last="1000"):
    folder = root / "userdata" / "5" / "config"
    folder.mkdir(parents=True)
    (folder / "localconfig.vdf").write_text(
        '"UserLocalConfigStore"\n{\n"Software"\n{\n"Valve"\n{\n"Steam"\n{\n"apps"\n{\n"10"\n{\n'
        f'"LastPlayed" "{last}"\n"Playtime" "{playtime}"\n}}\n}}\n}}\n}}\n}}\n}}\n', encoding="utf-8")


def test_counts_each_time_the_game_was_opened(tmp_path):
    log(tmp_path, "[2026-01-01 08:00:00] Client version: 1",
        "[2026-01-01 10:00:00] AppID 10 adding PID 1 as a tracked process \"a\"",
        "[2026-01-01 10:00:01] AppID 10 adding PID 2 as a tracked process \"b\"",  # the same opening
        "[2026-01-01 10:00:02] AppID 10 no longer tracking PID 1, exit code 0",
        "[2026-01-01 11:00:00] AppID 10 no longer tracking PID 2, exit code -1",
        "[2026-01-01 12:00:00] AppID 99 adding PID 7 as a tracked process \"other\"",
        "[2026-01-02 10:00:00] AppID 10 adding PID 3 as a tracked process \"a\"")
    assert game_sessions(tmp_path, 10) == Sessions(ts("2026-01-01 08:00:00"), 2, ts("2026-01-02 10:00:00"))


def test_a_launcher_that_hands_over_is_one_opening(tmp_path):
    log(tmp_path, "[2026-01-01 10:00:00] AppID 10 adding PID 1 as a tracked process \"launcher\"",
        "[2026-01-01 10:00:20] AppID 10 no longer tracking PID 1, exit code 0",
        "[2026-01-01 10:00:25] AppID 10 adding PID 2 as a tracked process \"game\"",
        "[2026-01-01 11:00:00] AppID 10 no longer tracking PID 2, exit code 0")
    assert game_sessions(tmp_path, 10) == Sessions(ts("2026-01-01 10:00:00"), 1, None)


def test_steam_restarting_ends_what_was_open(tmp_path):
    log(tmp_path, "[2026-01-01 10:00:00] AppID 10 adding PID 1 as a tracked process \"a\"",
        "[2026-01-03 08:00:00] Client version: 2")
    assert game_sessions(tmp_path, 10).open_since is None


def test_older_log_comes_first(tmp_path):
    log(tmp_path, "[2026-01-01 10:00:00] AppID 10 adding PID 1 as a tracked process \"a\"",
        "[2026-01-01 11:00:00] AppID 10 no longer tracking PID 1, exit code 0", name="gameprocess_log.previous.txt")
    log(tmp_path, "[2026-02-01 10:00:00] AppID 10 adding PID 1 as a tracked process \"a\"")
    assert game_sessions(tmp_path, 10) == Sessions(ts("2026-01-01 10:00:00"), 2, ts("2026-02-01 10:00:00"))


def test_no_log(tmp_path):
    assert game_sessions(tmp_path, 10) is None


def test_playtime_from_the_local_config(tmp_path):
    config(tmp_path)
    assert playtime_minutes(tmp_path, 5, 10) == 3405
    assert playtime_minutes(tmp_path, 5, 11) is None and playtime_minutes(tmp_path, 6, 10) is None


def test_playtime_includes_what_steam_did_not_save_yet(tmp_path):
    config(tmp_path, playtime="100", last="1000")
    assert playtime_minutes(tmp_path, 5, 10, open_since=4000, now=4000 + 1800) == 130  # saved before this session
    assert playtime_minutes(tmp_path, 5, 10, open_since=400, now=1000 + 600) == 110   # saved during it


def test_broken_config_is_no_answer(tmp_path):
    config(tmp_path, playtime="abc")
    assert playtime_minutes(tmp_path, 5, 10) is None


def test_an_impossible_date_in_the_log_is_skipped(tmp_path):
    log(tmp_path, "[2026-13-45 99:99:99] AppID 10 adding PID 1 as a tracked process \"a\"",
        "[2026-01-01 10:00:00] AppID 10 adding PID 2 as a tracked process \"a\"")
    assert game_sessions(tmp_path, 10) == Sessions(ts("2026-01-01 10:00:00"), 1, ts("2026-01-01 10:00:00"))
