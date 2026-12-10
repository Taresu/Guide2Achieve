import sys
from pathlib import Path

import pytest

from guide2achieve.steam.paths import find_steam_root, stats_dir


@pytest.mark.skipif(sys.platform == "win32", reason="symlinks need privileges on Windows")
def test_finds_dot_steam_symlink(tmp_path):
    real = tmp_path / ".steam" / "debian-installation"
    (real / "appcache" / "stats").mkdir(parents=True)
    (tmp_path / ".steam" / "steam").symlink_to(real)
    assert find_steam_root(tmp_path) == real.resolve()


def test_falls_back_to_local_share_then_flatpak(tmp_path):
    flat = tmp_path / ".var/app/com.valvesoftware.Steam/.local/share/Steam"
    (flat / "appcache" / "stats").mkdir(parents=True)
    assert find_steam_root(tmp_path) == flat.resolve()


def test_none_when_absent(tmp_path):
    assert find_steam_root(tmp_path) is None


def test_stats_dir(tmp_path):
    assert stats_dir(tmp_path) == tmp_path / "appcache" / "stats"


def test_game_name_from_manifest(tmp_path):
    from guide2achieve.steam.paths import game_name

    lib = tmp_path / "lib2"
    (lib / "steamapps").mkdir(parents=True)
    (tmp_path / "steamapps").mkdir()

    def vdf_path(p):  # Steam escapes backslashes in Windows paths: "C:\\Program Files (x86)\\Steam"
        return str(p).replace("\\", "\\\\")

    (tmp_path / "steamapps/libraryfolders.vdf").write_text(
        f'"libraryfolders"\n{{\n\t"0"\n\t{{\n\t\t"path"\t\t"{vdf_path(tmp_path)}"\n\t}}\n\t"1"\n\t{{\n\t\t"path"\t\t"{vdf_path(lib)}"\n\t}}\n}}\n')
    (lib / "steamapps/appmanifest_10.acf").write_text('"AppState"\n{\n\t"appid"\t\t"10"\n\t"name"\t\t"Elden Ring"\n}\n')
    assert game_name(tmp_path, 10) == "Elden Ring"
    assert game_name(tmp_path, 99) == "App 99"


def test_windows_candidates_registry_then_program_files(tmp_path):
    from guide2achieve.steam.paths import windows_candidates

    reg = {"SteamPath": "D:/Games/Steam"}.__getitem__
    env = {"ProgramFiles(x86)": "C:/Program Files (x86)", "ProgramFiles": "C:/Program Files"}
    assert windows_candidates(reg, env) == [
        Path("D:/Games/Steam"), Path("C:/Program Files (x86)/Steam"), Path("C:/Program Files/Steam")]


def test_windows_candidates_without_registry(tmp_path):
    from guide2achieve.steam.paths import windows_candidates

    def missing(name):
        raise FileNotFoundError(name)
    assert windows_candidates(missing, {}) == []


def test_extra_candidates_win_over_home(tmp_path):
    win = tmp_path / "win" / "Steam"
    (win / "appcache" / "stats").mkdir(parents=True)
    (tmp_path / ".local/share/Steam/appcache/stats").mkdir(parents=True)
    assert find_steam_root(tmp_path, extra=[tmp_path / "nope", win]) == win.resolve()
