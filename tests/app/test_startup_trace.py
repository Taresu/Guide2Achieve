from guide2achieve.app.startup_trace import record_startup_stage


def test_portable_startup_records_only_latest_stage(tmp_path):
    record_startup_stage("checking_steam", tmp_path, enabled=True)
    record_startup_stage("tray_ready", tmp_path, enabled=True)
    assert (tmp_path / "startup-status.log").read_text(encoding="utf-8") == "tray_ready\n"


def test_nonportable_startup_does_not_write(tmp_path):
    record_startup_stage("tray_ready", tmp_path, enabled=False)
    assert list(tmp_path.iterdir()) == []


def test_portable_startup_echoes_stage_to_console(tmp_path, capsys):
    record_startup_stage("checking_steam", tmp_path, enabled=True)
    assert "[Guide2Achieve] checking_steam" in capsys.readouterr().err
