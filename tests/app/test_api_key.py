import sys

from guide2achieve.app.api_key import delete_key, load_key, save_key


def test_save_key_is_private_and_roundtrips(tmp_path):
    p = tmp_path / "k"
    save_key("  ABC123\n", p)
    assert load_key(p) == "ABC123"
    if sys.platform != "win32":  # Windows has ACLs, not POSIX modes
        assert oct(p.stat().st_mode & 0o777) == "0o600"
    delete_key(p)
    assert load_key(p) is None
    delete_key(p)  # idempotente


def test_empty_file_is_no_key(tmp_path):
    p = tmp_path / "k"
    p.write_text("\n")
    assert load_key(p) is None
