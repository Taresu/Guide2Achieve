import sys

from guide2achieve.app.restart import RESTART_ENV, restart_app


def test_restart_spawns_same_interpreter_with_flag_then_quits():
    spawned, quit_calls = [], []
    restart_app(popen=lambda args, env, **kw: spawned.append((args, env, kw)), quit=lambda: quit_calls.append(1),
                platform="linux")
    args, env, kw = spawned[0]
    assert args == [sys.executable, "-P", "-m", "guide2achieve"]
    assert env[RESTART_ENV] == "1" and kw.get("start_new_session") is True
    assert quit_calls == [1]


def test_restart_failure_does_not_quit():
    def boom(*a, **k):
        raise OSError("nope")
    quit_calls = []
    assert restart_app(popen=boom, quit=lambda: quit_calls.append(1)) is False
    assert quit_calls == []


def test_restart_on_windows_detaches_without_console():
    spawned = []
    restart_app(popen=lambda args, env, **kw: spawned.append((args, env, kw)), quit=lambda: None,
                platform="win32")
    args, env, kw = spawned[0]
    assert args[1:] == ["-P", "-m", "guide2achieve"] and env[RESTART_ENV] == "1"
    assert "start_new_session" not in kw and kw["creationflags"] & 0x00000008  # DETACHED_PROCESS


def test_frozen_restart_runs_the_executable_directly(monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    spawned = []
    restart_app(popen=lambda args, **kw: spawned.append(args), quit=lambda: None, platform="win32")
    assert spawned == [[sys.executable]]


def test_frozen_autostart_uses_executable_only(monkeypatch):
    from guide2achieve.app.autostart import launch_command
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert launch_command("win32") == f'"{sys.executable}"'
