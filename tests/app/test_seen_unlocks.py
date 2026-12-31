from guide2achieve.app.seen_unlocks import SeenUnlocks


def test_seen_survives_restart_and_never_goes_back(tmp_path):
    path = tmp_path / "seen.json"
    s = SeenUnlocks(path)
    assert s.last(10) is None
    s.mark(10, 50)
    s.mark(10, 40)
    assert SeenUnlocks(path).last(10) == 50


def test_broken_file_is_ignored(tmp_path):
    path = tmp_path / "seen.json"
    path.write_text("[1")
    assert SeenUnlocks(path).last(10) is None
    path.write_text('{"10": "x", "11": 5}')
    s = SeenUnlocks(path)
    assert s.last(10) is None and s.last(11) == 5
