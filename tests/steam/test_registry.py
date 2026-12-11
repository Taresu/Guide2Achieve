from guide2achieve.steam.registry import steam_value


def test_reads_through_reader():
    assert steam_value("SteamPath", {"SteamPath": "c:/program files (x86)/steam"}.__getitem__) \
        == "c:/program files (x86)/steam"


def test_missing_value_is_none():
    def reader(name):
        raise FileNotFoundError(name)
    assert steam_value("Language", reader) is None


def test_off_windows_without_reader_is_none(monkeypatch):
    monkeypatch.setattr("sys.platform", "linux")
    assert steam_value("SteamPath") is None
