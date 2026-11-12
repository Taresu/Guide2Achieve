from guide2achieve.app.autostart import is_autostart, set_autostart


def test_autostart_creates_and_removes(tmp_path):
    set_autostart(True, tmp_path)
    f = tmp_path / ".config/autostart/guide2achieve.desktop"
    text = f.read_text()
    assert "Exec=guide2achieve" in text and "[Desktop Entry]" in text
    assert is_autostart(tmp_path)
    set_autostart(False, tmp_path)
    assert not f.exists() and not is_autostart(tmp_path)
    set_autostart(False, tmp_path)  # idempotente
