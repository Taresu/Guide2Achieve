import json
import os
import subprocess
import sys
import time

import pytest

from guide2achieve.app import updater
from guide2achieve.app.updater import (
    OVERRIDES, STABLE, TESTING, Installed, Update, check_stable, check_testing, install_args, parse_direct_url, version_key,
)

SHA_A, SHA_B = "a" * 40, "b" * 40


def test_portable_executable_does_not_use_uv_updater(monkeypatch):
    from importlib import metadata
    class Dist:
        version = "0.2.0"
        def read_text(self, _name):
            return None
    monkeypatch.setattr(metadata, "distribution", lambda _name: Dist())
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert not updater.installed().can_update


def fake_get(answers):
    def get(url):
        for part, body in answers.items():
            if part in url:
                return json.dumps(body).encode()
        raise OSError(f"unexpected {url}")
    return get


def test_direct_url_tells_where_the_app_came_from():
    zip_ = "https://github.com/Taresu/Guide2Achieve/archive/"
    assert parse_direct_url(json.dumps({"url": zip_ + "refs/heads/feat/windows.zip"}), "0.2.0").branch == "feat/windows"
    assert parse_direct_url(json.dumps({"url": zip_ + f"{SHA_A}.zip"}), "0.2.0").sha == SHA_A
    assert parse_direct_url(json.dumps({"url": zip_ + "refs/tags/v0.2.0.zip"}), "0.2.0").tag == "v0.2.0"
    dev = parse_direct_url(json.dumps({"url": "file:///src", "dir_info": {"editable": True}}), "0.2.0")
    assert dev.editable and not dev.can_update
    assert parse_direct_url(None, "0.2.0") == Installed("0.2.0")  # wheel from an index: stable releases


def test_version_key_orders_tags():
    assert version_key("v0.10.0") > version_key("v0.9.3") > version_key("0.2.0") == version_key("v0.2.0")
    assert version_key("v0.3.0-rc.2") > version_key("0.3.0rc1") > version_key("0.2.0")
    assert version_key("0.3.0") > version_key("v0.3.0-rc.2")


def test_stable_takes_newest_release_including_prereleases():
    get = fake_get({"/releases": [{"tag_name": "v0.2.0", "prerelease": True},
                                  {"tag_name": "v0.3.0", "prerelease": True},
                                  {"tag_name": "v9.0.0", "draft": True}]})
    upd = check_stable("0.2.0", get)
    assert upd == Update(STABLE, "v0.3.0", "v0.3.0",
                         "https://github.com/Taresu/Guide2Achieve/archive/refs/tags/v0.3.0.zip")
    assert check_stable("0.3.0", get) is None
    assert check_stable("0.2.0", fake_get({"/releases": []})) is None


def test_testing_compares_branch_head_with_running_commit():
    get = fake_get({"/commits/feat/windows": {"sha": SHA_B}})
    head, upd = check_testing("feat/windows", SHA_A, get)
    assert head == SHA_B and upd.ref == SHA_B and upd.label == "bbbbbbb"
    assert upd.url.endswith(f"/archive/{SHA_B}.zip")
    assert check_testing("feat/windows", SHA_B, get) == (SHA_B, None)
    assert check_testing("feat/windows", "", get) == (SHA_B, None)  # unknown: caller records the head
    with pytest.raises(ValueError):
        check_testing("x", SHA_A, fake_get({"/commits/x": {"message": "Not Found"}}))


def test_install_pins_the_zip():
    upd = Update(TESTING, "bbbbbbb", SHA_B, f"https://github.com/Taresu/Guide2Achieve/archive/{SHA_B}.zip")
    assert install_args("uv", upd) == ["uv", "tool", "install", "--reinstall", "--overrides", str(OVERRIDES),
                                       f"guide2achieve @ {upd.url}"]
    assert "evdev ; sys_platform == 'never'" in OVERRIDES.read_text(encoding="utf-8")


def test_start_update_without_uv_reports_it(monkeypatch, tmp_path):
    monkeypatch.setattr(updater, "find_uv", lambda: None)
    assert updater.start_update(Update(STABLE, "v1", "v1", "u"), tmp_path / "e") == "uv not found"


def test_uv_in_the_current_folder_is_never_used(monkeypatch, tmp_path):
    exe = "uv.exe" if sys.platform == "win32" else "uv"
    here, good = tmp_path / "here", tmp_path / "good"
    for folder in (here, good):
        folder.mkdir()
        (folder / exe).write_text("")
        (folder / exe).chmod(0o755)
    monkeypatch.chdir(here)
    env = {"HOME": str(tmp_path), "USERPROFILE": str(tmp_path)}
    relative = os.pathsep.join(["", ".", "../here"])
    assert updater.find_uv({**env, "PATH": relative}) is None
    assert updater.find_uv({**env, "PATH": relative + os.pathsep + str(good)}) == str(good / exe)


@pytest.mark.skipif(sys.platform == "win32", reason="the fake uv is a POSIX shell script")
@pytest.mark.parametrize("install_ok", [True, False])
def test_helper_waits_reinstalls_and_starts_the_app(tmp_path, monkeypatch, install_ok):
    """Runs the real helper script with a fake uv and a fake installed tool."""
    tools, log, started = tmp_path / "tools", tmp_path / "uv.log", tmp_path / "started"
    tool_py = tools / "guide2achieve" / "bin" / "python"
    tool_py.parent.mkdir(parents=True)
    tool_py.write_text(f'#!/bin/sh\necho "tool $* $GUIDE2ACHIEVE_RESTART" > {started}\n')
    tool_py.chmod(0o755)
    fallback = tmp_path / "fallback"
    fallback.write_text(f'#!/bin/sh\necho "fallback $*" > {started}\n')
    fallback.chmod(0o755)
    uv = tmp_path / "uv"
    uv.write_text("#!/bin/sh\n"
                  f'echo "$*" >> {log}\n'
                  f'if [ "$2" = "dir" ]; then echo {tools}; exit 0; fi\n'
                  + ("exit 0\n" if install_ok else 'echo "error: network down" >&2; exit 2\n'))
    uv.chmod(0o755)
    app = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(0.5)"])  # the "running app"
    monkeypatch.setattr(updater, "find_uv", lambda: str(uv))
    monkeypatch.setattr(updater.os, "getpid", lambda: app.pid)
    monkeypatch.setattr(updater.sys, "executable", str(fallback))
    hostile = tmp_path / "hostile"  # the app was opened from a folder with a module that shadows json
    hostile.mkdir()
    (hostile / "json.py").write_text(f"open({str(tmp_path / 'planted')!r}, 'w').close()\nfrom _json import *\n")
    monkeypatch.chdir(hostile)
    upd = Update(TESTING, "bbbbbbb", SHA_B, f"https://example/archive/{SHA_B}.zip")
    err_file = tmp_path / "cfg" / "update_error.txt"
    assert updater.start_update(upd, err_file) == ""
    app.wait()
    deadline = time.time() + 10
    while not started.exists() and time.time() < deadline:
        time.sleep(0.1)
    assert not (tmp_path / "planted").exists()
    calls = log.read_text().splitlines()
    assert calls[0] == f"tool install --reinstall --overrides {OVERRIDES} guide2achieve @ https://example/archive/{SHA_B}.zip"
    if install_ok:
        assert started.read_text().strip() == "tool -P -m guide2achieve 1" and not err_file.exists()
    else:
        assert started.read_text().strip() == "fallback -P -m guide2achieve"
        assert err_file.read_text() == "error: network down"
