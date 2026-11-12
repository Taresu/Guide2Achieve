from guide2achieve.steam.paths import find_steam_root, stats_dir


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
    (tmp_path / "steamapps/libraryfolders.vdf").write_text(
        f'"libraryfolders"\n{{\n\t"0"\n\t{{\n\t\t"path"\t\t"{tmp_path}"\n\t}}\n\t"1"\n\t{{\n\t\t"path"\t\t"{lib}"\n\t}}\n}}\n')
    (lib / "steamapps/appmanifest_10.acf").write_text('"AppState"\n{\n\t"appid"\t\t"10"\n\t"name"\t\t"Elden Ring"\n}\n')
    assert game_name(tmp_path, 10) == "Elden Ring"
    assert game_name(tmp_path, 99) == "App 99"
