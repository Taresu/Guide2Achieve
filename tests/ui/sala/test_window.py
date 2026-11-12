from pathlib import Path

from guide2achieve.app.settings import Settings
from guide2achieve.services.library_db import LibraryDb
from guide2achieve.services.steam_api import OwnedGame, Profile, SchemaAchievement, SteamApiError
from guide2achieve.steam.account import SteamUser
from guide2achieve.ui.gamepad import GamepadWatcher, NavAction
from guide2achieve.ui.sala.window import SalaContext, SalaWindow
from tests.helpers import FakeIcons


class FakeCovers:
    def path_for(self, appid, _icon=""):
        return None


class Rarity:
    def percentages(self, appid):
        return {}


class FakeApi:
    fail = None

    def __init__(self, key, steamid, lang="english"):
        self.key = key

    def profile(self):
        return Profile(1, "Fire", "")

    def owned_games(self):
        if FakeApi.fail:
            raise SteamApiError(FakeApi.fail, 403)
        return [OwnedGame(10, "Jogo", 5, 900)]

    def schema(self, appid):
        return [SchemaAchievement("A", "Aa", "d", False, "", "")]

    def player_achievements(self, appid):
        return {"A": 50}


def ctx(tmp_path, key=None):
    kp = tmp_path / "key"
    if key:
        kp.write_text(key)
    saved = []
    c = SalaContext(user=SteamUser(76561197960265733, 5, "Fire"), sdir=tmp_path, root=tmp_path, lang="english",
                    rarity=Rarity(), icons=FakeIcons(), covers=FakeCovers(),
                    gamepad=GamepadWatcher([6, 3], pattern="/nonexistent/js*"), settings=Settings(),
                    save=lambda: saved.append(1), key_path=kp, api_factory=FakeApi,
                    db_factory=lambda steamid: LibraryDb(tmp_path / f"lib-{steamid}.sqlite3"))
    return c, saved


def test_without_key_shows_key_card_and_local_only(qtbot, tmp_path, make_schema, make_userstats):
    make_schema(10, [{"stat": 1, "bit": 0, "name": "A"}])
    make_userstats(5, 10, {1: {"data": 1, "times": {0: 7}}})
    c, _ = ctx(tmp_path)
    w = SalaWindow(c)
    qtbot.addWidget(w)
    w.open()
    assert w.key_card_visible()
    w.skip_key()
    qtbot.waitUntil(lambda: w.game_count() == 1, timeout=3000)
    assert not w.key_card_visible() and w.banner_text()


def test_validate_key_success_saves_and_syncs(qtbot, tmp_path):
    FakeApi.fail = None
    c, _ = ctx(tmp_path)
    w = SalaWindow(c)
    qtbot.addWidget(w)
    w.open()
    w.submit_key("  NEWKEY ")
    qtbot.waitUntil(lambda: w.game_count() == 1, timeout=3000)
    assert c.key_path.read_text() == "NEWKEY" and not w.key_card_visible()


def test_validate_invalid_key_shows_message(qtbot, tmp_path):
    FakeApi.fail = "invalid_key"
    c, _ = ctx(tmp_path)
    w = SalaWindow(c)
    qtbot.addWidget(w)
    w.open()
    w.submit_key("BAD")
    qtbot.waitUntil(lambda: "inválida" in w.key_message().lower(), timeout=3000)
    assert not c.key_path.exists() and w.key_card_visible()
    FakeApi.fail = None


def test_sidebar_switches_sections_by_nav(qtbot, tmp_path):
    c, _ = ctx(tmp_path, key="K")
    w = SalaWindow(c)
    qtbot.addWidget(w)
    w.open()
    assert w.section() == 0
    w.handle_nav(NavAction.NEXT_TAB)
    assert w.section() == 1
    w.handle_nav(NavAction.PREV_TAB)
    w.handle_nav(NavAction.PREV_TAB)
    assert w.section() == 3


def test_close_cancels_sync_and_saves_geometry(qtbot, tmp_path):
    c, saved = ctx(tmp_path, key="K")
    w = SalaWindow(c)
    qtbot.addWidget(w)
    w.open()
    w.close()
    assert c.settings.sala_geometry and saved


def test_nav_without_grab_when_active(qtbot, tmp_path):
    c, _ = ctx(tmp_path, key="K")
    w = SalaWindow(c)
    qtbot.addWidget(w)
    w.open()
    w.set_active(True)
    assert c.gamepad.nav_enabled and c.gamepad._grab_on_nav is False
    w.set_active(False)
    assert not c.gamepad.nav_enabled


def test_open_game_from_missing_jumps_to_games(qtbot, tmp_path):
    c, _ = ctx(tmp_path, key="K")
    w = SalaWindow(c)
    qtbot.addWidget(w)
    w.open()
    qtbot.waitUntil(lambda: w.game_count() == 1, timeout=3000)
    w.open_game(10)
    assert w.section() == 3 and w.games.showing_game()


def test_key_card_text_is_not_clipped(qtbot, tmp_path):
    c, _ = ctx(tmp_path)
    w = SalaWindow(c)
    qtbot.addWidget(w)
    w.resize(1280, 800)
    w.open()
    w.resize(1280, 800)
    qtbot.wait(50)
    steps = w._key.steps
    assert w._key.width() >= 600
    assert steps.height() >= steps.heightForWidth(steps.width())  # nenhuma linha cortada
    assert "3." in steps.text()
