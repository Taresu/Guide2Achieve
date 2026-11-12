from guide2achieve.app.settings import Settings


def test_settings_roundtrip(tmp_path):
    p = tmp_path / "sub" / "s.json"
    s = Settings(volume=0.3, first_run_done=True, sound_enabled=False)
    s.save(p)
    assert Settings.load(p) == s


def test_settings_invalid_file_returns_defaults(tmp_path):
    p = tmp_path / "s.json"
    p.write_text("{not json")
    assert Settings.load(p) == Settings()


def test_settings_missing_file_and_unknown_keys(tmp_path):
    assert Settings.load(tmp_path / "nope.json") == Settings()
    p = tmp_path / "s.json"
    p.write_text('{"volume": 0.5, "futuro": 1}')
    assert Settings.load(p) == Settings(volume=0.5)
