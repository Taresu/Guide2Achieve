import sys

from guide2achieve.app.restart import RESTART_ENV, restart_app


def test_restart_spawns_same_interpreter_with_flag_then_quits():
    spawned, quit_calls = [], []
    restart_app(popen=lambda args, env, **kw: spawned.append((args, env, kw)), quit=lambda: quit_calls.append(1))
    args, env, kw = spawned[0]
    assert args == [sys.executable, "-m", "guide2achieve"]
    assert env[RESTART_ENV] == "1" and kw.get("start_new_session") is True
    assert quit_calls == [1]


def test_restart_failure_does_not_quit():
    def boom(*a, **k):
        raise OSError("nope")
    quit_calls = []
    assert restart_app(popen=boom, quit=lambda: quit_calls.append(1)) is False
    assert quit_calls == []
