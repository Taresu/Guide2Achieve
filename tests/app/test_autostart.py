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


class FakeRun:
    def __init__(self):
        self.value = None

    def get(self):
        return self.value

    def set(self, command):
        self.value = command

    def delete(self):
        self.value = None


def test_autostart_windows_run_key(tmp_path):
    run = FakeRun()
    assert not is_autostart(store=run)
    set_autostart(True, command='"C:/Py/pythonw.exe" -m guide2achieve', store=run)
    assert run.value == '"C:/Py/pythonw.exe" -m guide2achieve' and is_autostart(store=run)
    set_autostart(False, store=run)
    set_autostart(False, store=run)  # idempotent
    assert not is_autostart(store=run)
    assert not (tmp_path / ".config").exists()


def test_gui_python_prefers_pythonw(tmp_path):
    from guide2achieve.app.autostart import gui_python

    exe = tmp_path / "python.exe"
    exe.touch()
    assert gui_python(str(exe)) == str(exe)  # no pythonw next to it
    (tmp_path / "pythonw.exe").touch()
    assert gui_python(str(exe)) == str(tmp_path / "pythonw.exe")


def test_launch_command_windows_quotes_interpreter():
    from guide2achieve.app.autostart import launch_command

    cmd = launch_command("win32")
    assert cmd.startswith('"') and cmd.endswith('" -m guide2achieve')


def test_autostart_command_marks_the_launch():
    from guide2achieve.app.autostart import AUTOSTART_FLAG, autostart_command, launch_command

    assert autostart_command("win32") == f"{launch_command('win32')} {AUTOSTART_FLAG}"


def test_autostart_launch_is_detected_from_argv():
    from guide2achieve.app.autostart import is_autostart_launch

    assert is_autostart_launch(["guide2achieve", "--autostart"])
    assert not is_autostart_launch(["guide2achieve"])


def test_autostart_entry_on_linux_carries_the_flag(tmp_path):
    set_autostart(True, tmp_path, command="guide2achieve --autostart")
    assert "Exec=guide2achieve --autostart" in (tmp_path / ".config/autostart/guide2achieve.desktop").read_text()
