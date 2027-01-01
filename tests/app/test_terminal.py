import signal

import pytest

from guide2achieve.app.terminal import handle_terminal_keys


@pytest.fixture(autouse=True)
def restore_signals():
    names = [s for s in ("SIGINT", "SIGTERM", "SIGTSTP") if hasattr(signal, s)]
    before = {s: signal.getsignal(getattr(signal, s)) for s in names}
    yield
    for s, handler in before.items():
        signal.signal(getattr(signal, s), handler)


def test_ctrl_c_and_termination_close_the_app():
    closed = []
    handle_terminal_keys(lambda: closed.append(1))
    signal.raise_signal(signal.SIGINT)
    signal.raise_signal(signal.SIGTERM)
    assert closed == [1, 1]


@pytest.mark.skipif(not hasattr(signal, "SIGTSTP"), reason="there is no Ctrl+Z pause on Windows")
def test_ctrl_z_does_not_freeze_the_app():
    closed = []
    handle_terminal_keys(lambda: closed.append(1))
    assert signal.getsignal(signal.SIGTSTP) not in (signal.SIG_DFL, signal.SIG_IGN)  # the default pauses; the other is inherited
    signal.raise_signal(signal.SIGTSTP)  # still running
    assert closed == []
