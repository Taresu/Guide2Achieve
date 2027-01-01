import sys
import tomllib
from pathlib import Path

from guide2achieve import __version__
from guide2achieve.app.tray import Tray
from guide2achieve.app.settings import Settings
from guide2achieve.app.updater import Installed
from guide2achieve.app.version import version_text


class _Stub:
    def __getattr__(self, name):
        return lambda *a, **k: None


def test_version_matches_the_package():
    project = tomllib.loads((Path(__file__).parents[2] / "pyproject.toml").read_text(encoding="utf-8"))
    assert __version__ == project["project"]["version"]


def test_version_says_which_build_is_running(monkeypatch):
    assert version_text(Installed("0", tag="v1")) == __version__
    assert version_text(Installed("0", sha="abcdef1234")) == f"{__version__} (test build abcdef1)"
    assert version_text(Installed("0", branch="main")) == f"{__version__} (test build main)"
    assert version_text(Installed("0", editable=True)) == f"{__version__} (development)"
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert version_text(Installed("0", editable=True)) == f"{__version__} (portable)"


def test_tray_shows_the_version_and_opens_the_releases(qtbot, monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    opened = []
    monkeypatch.setattr("guide2achieve.app.tray.webbrowser.open", opened.append)
    tray = Tray(Settings(), lambda: None, _Stub(), _Stub(), _Stub())
    assert f"Guide2Achieve {__version__}" in tray.icon.toolTip()
    next(a for a in tray._menu.actions() if a.text().startswith(f"Guide2Achieve {__version__}")).trigger()
    assert opened == ["https://github.com/Taresu/Guide2Achieve/releases"]
