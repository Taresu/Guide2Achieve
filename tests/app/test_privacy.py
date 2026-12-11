from guide2achieve.app.privacy import clear_pending_data, schedule_data_removal
import pytest


def test_scheduled_removal_clears_key_and_cache_but_preserves_settings(tmp_path):
    config, cache = tmp_path / "config", tmp_path / "cache"
    config.mkdir()
    cache.mkdir()
    (config / "steam_api_key").write_text("example")
    (config / "settings.json").write_text("{}")
    (cache / "library-123.sqlite3").write_text("example")
    schedule_data_removal(config)
    assert clear_pending_data(config, cache)
    assert not (config / "steam_api_key").exists()
    assert not cache.exists()
    assert (config / "settings.json").exists()
    assert not clear_pending_data(config, cache)


def test_no_removal_without_schedule(tmp_path):
    config, cache = tmp_path / "config", tmp_path / "cache"
    config.mkdir()
    cache.mkdir()
    (cache / "data").write_text("example")
    assert not clear_pending_data(config, cache)
    assert (cache / "data").exists()


def test_removal_failure_keeps_request_for_retry(tmp_path, monkeypatch):
    config, cache = tmp_path / "config", tmp_path / "cache"
    cache.mkdir()
    schedule_data_removal(config)
    def fail(_path):
        raise PermissionError("denied")
    monkeypatch.setattr("guide2achieve.app.privacy.shutil.rmtree", fail)
    with pytest.raises(PermissionError):
        clear_pending_data(config, cache)
    assert (config / "remove-local-data.pending").exists()


def test_removal_deletes_manual_progress(tmp_path):
    config, cache = tmp_path / "config", tmp_path / "cache"
    config.mkdir()
    (config / "manual_progress.json").write_text('{"10": {"A": 3}}')
    schedule_data_removal(config)
    assert clear_pending_data(config, cache)
    assert not (config / "manual_progress.json").exists()
