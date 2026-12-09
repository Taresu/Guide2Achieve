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


def test_new_fields_defaults_and_invalid_combo(tmp_path):
    p = tmp_path / "s.json"
    p.write_text('{"pad_combo": [6], "panel_hotkey": "<ctrl>+<alt>+g"}')
    s = Settings.load(p)
    assert s.pad_combo == [6, 3] and s.panel_hotkey == "<ctrl>+<alt>+g" and s.reveal_hidden is False
    p.write_text('{"pad_combo": [6, "x"]}')
    assert Settings.load(p).pad_combo == [6, 3]
    p.write_text('{"pad_combo": [2, 6]}')
    assert Settings.load(p).pad_combo == [2, 6]
    assert Settings().panel_hotkey == "<ctrl>+<shift>+a"


def test_pause_settings_defaults(tmp_path):
    s = Settings()
    assert s.pause_game is True and s.pause_key == "esc"


def test_pause_hold_default():
    assert Settings().pause_hold_ms == 200


def test_sala_geometry_default():
    assert Settings().sala_geometry == ""


def test_language_defaults_to_english_and_rejects_unknown(tmp_path):
    assert Settings().language == "en"
    assert Settings(language="pt-BR").language == "pt-BR"
    assert Settings(language="fr").language == "en"
    p = tmp_path / "s.json"
    Settings(language="pt-BR").save(p)
    assert Settings.load(p).language == "pt-BR"
