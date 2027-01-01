import pytest

import json

from guide2achieve.app.settings import Settings
from guide2achieve.app.update_manager import UpdateManager, resolve_channel
from guide2achieve.app.updater import Installed

SHA_A, SHA_B = "a" * 40, "b" * 40


def get_head(sha):
    return lambda url: json.dumps({"sha": sha}).encode()


def manager(tmp_path, installed, get, apply=None, settings=None):
    s = settings or Settings()
    saves = []
    m = UpdateManager(s, lambda: saves.append(1), installed, get=get,
                      apply=apply or (lambda upd, err: ""), error_file=tmp_path / "update_error.txt")
    return m, s, saves


def test_channel_comes_from_the_install():
    s = Settings()
    assert resolve_channel(s, Installed("0.2.0", branch="feat/x"))
    assert (s.update_channel, s.update_branch) == ("testing", "feat/x")
    s = Settings()
    resolve_channel(s, Installed("0.2.0", tag="v0.2.0"))
    assert (s.update_channel, s.update_branch) == ("stable", "experimental")  # what "Test builds" would follow
    assert not resolve_channel(s, Installed("0.2.0", branch="other"))  # the user's choice stays


@pytest.mark.parametrize("branch", ("feat/windows", "feat/trophy-reveal", "fix/security-0.4.1"))
def test_retired_branch_moves_to_experimental(branch):
    """Merged and deleted: its testers would stop getting updates."""
    s = Settings(update_channel="testing", update_branch=branch)
    assert resolve_channel(s, Installed("0.2.0"))
    assert (s.update_channel, s.update_branch) == ("testing", "experimental")
    s = Settings()
    resolve_channel(s, Installed("0.2.0", branch=branch))
    assert s.update_branch == "experimental"


def test_test_builds_come_from_experimental_unless_main_was_chosen():
    s = Settings(update_channel="stable", update_branch="main")  # the old default, never used
    assert resolve_channel(s, Installed("0.4.1", tag="v0.4.1"))
    assert (s.update_channel, s.update_branch) == ("stable", "experimental")
    s = Settings(update_channel="testing", update_branch="main")
    assert not resolve_channel(s, Installed("0.4.1", sha="a" * 40)) and s.update_branch == "main"


def test_branch_install_records_head_then_offers_newer_commit(qtbot, tmp_path):
    m, s, _ = manager(tmp_path, Installed("0.2.0", branch="feat/x"), get_head(SHA_A))
    with qtbot.waitSignal(m.up_to_date):
        m.check_now()
    assert s.testing_sha == SHA_A  # the build running now
    m._get = get_head(SHA_B)
    with qtbot.waitSignal(m.available) as sig:
        m.check_now()
    assert sig.args[0].ref == SHA_B


def test_pinned_install_uses_its_own_commit(qtbot, tmp_path):
    m, s, _ = manager(tmp_path, Installed("0.2.0", sha=SHA_B), get_head(SHA_B))
    s.testing_sha = SHA_A  # stale value from an older install is ignored
    s.update_channel, s.update_branch = "testing", "feat/x"
    with qtbot.waitSignal(m.up_to_date):
        m.check_now()


def test_offline_check_fails_quietly(qtbot, tmp_path):
    def offline(url):
        raise OSError("offline")
    m, _, _ = manager(tmp_path, Installed("0.2.0", tag="v0.2.0"), offline)
    with qtbot.waitSignal(m.failed) as sig:
        m.check_now(manual=False)
    assert sig.args == ["offline", False]


def test_install_success_asks_to_quit_and_failure_reports(qtbot, tmp_path):
    m, _, _ = manager(tmp_path, Installed("0.2.0", branch="feat/x"), get_head(SHA_B))
    m.settings.testing_sha = SHA_A
    m.check_now()
    with qtbot.waitSignal(m.installed_ok):
        m.install()
    m2, _, _ = manager(tmp_path, Installed("0.2.0", branch="feat/x"), get_head(SHA_B),
                       apply=lambda upd, err: "uv not found")
    m2.settings.testing_sha = SHA_A
    m2.check_now()
    with qtbot.waitSignal(m2.install_failed) as sig:
        m2.install()
    assert sig.args == ["uv not found"]


def test_error_from_last_update_is_shown_once(qtbot, tmp_path):
    (tmp_path / "update_error.txt").write_text("error: network down", encoding="utf-8")
    m, _, _ = manager(tmp_path, Installed("0.2.0", editable=True), get_head(SHA_A))
    with qtbot.waitSignal(m.install_failed) as sig:
        m.start()
    assert sig.args == ["error: network down"] and not (tmp_path / "update_error.txt").exists()


def test_development_install_never_checks(tmp_path):
    def boom(url):
        raise AssertionError("no network for dev installs")
    m, _, _ = manager(tmp_path, Installed("0", editable=True), boom)
    assert not m.enabled
    m.check(manual=True)  # no thread, no request
