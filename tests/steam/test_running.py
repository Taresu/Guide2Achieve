from guide2achieve.steam.running import current_game, running_games


def fake_proc(root, pid, args, start):
    d = root / str(pid)
    d.mkdir()
    (d / "cmdline").write_bytes(b"\0".join(a.encode() for a in args) + b"\0")
    (d / "stat").write_text(f"{pid} (reaper) S " + " ".join(["0"] * 18) + f" {start} 0 0")


def test_detects_reaper(tmp_path):
    fake_proc(tmp_path, 10, ["/x/reaper", "SteamLaunch", "AppId=1454400", "--", "game"], 500)
    fake_proc(tmp_path, 11, ["/usr/bin/bash"], 900)
    assert running_games(tmp_path) == [(1454400, 500)]
    assert current_game(tmp_path) == 1454400


def test_newest_launch_wins(tmp_path):
    fake_proc(tmp_path, 10, ["reaper", "SteamLaunch", "AppId=431960"], 100)  # Wallpaper Engine
    fake_proc(tmp_path, 20, ["reaper", "SteamLaunch", "AppId=1454400"], 800)
    assert current_game(tmp_path) == 1454400


def test_same_app_many_processes_keeps_newest(tmp_path):
    fake_proc(tmp_path, 10, ["reaper", "SteamLaunch", "AppId=7"], 100)
    fake_proc(tmp_path, 11, ["x", "SteamLaunch", "AppId=7"], 300)
    assert running_games(tmp_path) == [(7, 300)]


def test_none_and_unreadable(tmp_path):
    assert current_game(tmp_path) is None
    (tmp_path / "33").mkdir()  # process vanished mid-read
    (tmp_path / "self").mkdir()
    assert current_game(tmp_path) is None


def test_process_name_with_parens_and_spaces(tmp_path):
    d = tmp_path / "40"; d.mkdir()
    (d / "cmdline").write_bytes(b"reaper\0SteamLaunch\0AppId=9\0")
    (d / "stat").write_text("40 (weird ) name) S " + " ".join(["0"] * 18) + " 777 0 0")
    assert running_games(tmp_path) == [(9, 777)]


def test_windows_running_app_id():
    from guide2achieve.steam.running import windows_running_games

    assert windows_running_games({"RunningAppID": 1454400}.__getitem__) == [(1454400, 0)]
    assert windows_running_games({"RunningAppID": 0}.__getitem__) == []

    def missing(name):
        raise FileNotFoundError(name)
    assert windows_running_games(missing) == []


def test_running_games_dispatches_to_registry_on_windows(monkeypatch):
    import guide2achieve.steam.running as running

    monkeypatch.setattr("sys.platform", "win32")
    monkeypatch.setattr(running, "windows_running_games", lambda: [(7, 0)])
    assert running.running_games() == [(7, 0)]
    assert running.current_game() == 7
