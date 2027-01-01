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
        return [OwnedGame(10, "Game", 5, 900)]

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
    qtbot.waitUntil(lambda: "invalid" in w.key_message().lower(), timeout=3000)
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
    assert w.section() == 6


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
    assert w.section() == 4 and w.games.showing_game()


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
    assert steps.height() >= steps.heightForWidth(steps.width())  # no line gets cut
    assert "3." in steps.text()


def test_saved_key_shows_status_before_explicit_replacement(qtbot, tmp_path):
    c, _ = ctx(tmp_path, key="SAVED")
    w = SalaWindow(c)
    qtbot.addWidget(w)
    w.show()
    w.show_key_card()
    assert w.key_card_visible()
    assert not w._key.field.isVisible()
    assert not w._key.steps.isVisible()
    assert w._key.change.isVisible() and w._key.remove.isVisible() and w._key.test.isVisible()
    assert "saved" in w._key.status.text().lower()
    from PySide6.QtCore import Qt
    qtbot.mouseClick(w._key.change, Qt.LeftButton)
    assert w._key.field.isVisible() and w._key.steps.isVisible()
    assert c.key_path.read_text() == "SAVED"


def test_rejected_saved_key_prompts_for_replacement(qtbot, tmp_path):
    from guide2achieve.app.library_sync import SyncReport
    c, _ = ctx(tmp_path, key="SAVED")
    w = SalaWindow(c)
    qtbot.addWidget(w)
    w.show()
    w._on_sync_finished(SyncReport(error_kind="invalid_key"))
    assert w.key_card_visible() and w._key.field.isVisible()
    assert "invalid" in w.key_message().lower()
    assert c.key_path.read_text() == "SAVED"


def test_removing_key_opens_registration(qtbot, tmp_path):
    c, _ = ctx(tmp_path, key="SAVED")
    w = SalaWindow(c)
    qtbot.addWidget(w)
    w.show()
    w.show_key_card()
    w.remove_key()
    assert not c.key_path.exists()
    assert w._key.field.isVisible() and not w._key.change.isVisible()


def test_saved_key_can_be_tested_without_reentering_it(qtbot, tmp_path):
    from PySide6.QtCore import Qt
    FakeApi.fail = None
    c, _ = ctx(tmp_path, key="SAVED")
    w = SalaWindow(c)
    qtbot.addWidget(w)
    w.show()
    w.show_key_card()
    qtbot.mouseClick(w._key.test, Qt.LeftButton)
    qtbot.waitUntil(lambda: w.game_count() == 1, timeout=5000)
    assert c.key_path.read_text() == "SAVED" and not w.key_card_visible()


def test_failed_saved_key_test_opens_replacement_form(qtbot, tmp_path):
    from PySide6.QtCore import Qt
    FakeApi.fail = "invalid_key"
    try:
        c, _ = ctx(tmp_path, key="SAVED")
        w = SalaWindow(c)
        qtbot.addWidget(w)
        w.show()
        w.show_key_card()
        qtbot.mouseClick(w._key.test, Qt.LeftButton)
        qtbot.waitUntil(lambda: "invalid" in w.key_message().lower(), timeout=3000)
        assert w._key.field.isVisible() and c.key_path.read_text() == "SAVED"
    finally:
        FakeApi.fail = None


def test_reveal_secrets_choice_is_saved_and_shared(qtbot, tmp_path):
    c, saved = ctx(tmp_path)
    c.settings.reveal_hidden = True
    w = SalaWindow(c)
    qtbot.addWidget(w)
    assert w.missing.reveal_all and w.next.reveal_all
    w.missing.set_reveal_all(False, notify=True)
    assert c.settings.reveal_hidden is False and saved and not w.next.reveal_all


def test_unlock_refreshes_the_open_game_page(qtbot, tmp_path, make_schema, make_userstats):
    make_schema(10, [{"stat": 1, "bit": b, "name": f"A{b}"} for b in range(3)])
    make_userstats(5, 10, {1: {"data": 1, "times": {0: 7}}})
    c, _ = ctx(tmp_path)
    w = SalaWindow(c)
    qtbot.addWidget(w)
    w.open()
    w.skip_key()
    qtbot.waitUntil(lambda: w.game_count() == 1 and bool(w.games._all), timeout=3000)
    w.open_game(10)
    panel = w.games.panel
    panel.query = "a"                                 # the view state must survive the refresh
    assert "1/3" in panel.header_text()
    make_userstats(5, 10, {1: {"data": 3, "times": {0: 7, 1: 8}}})
    w.refresh_local()
    qtbot.waitUntil(lambda: "2/3" in panel.header_text(), timeout=3000)
    assert w.games.showing_game() and panel.query == "a"


def _with_trophies(qtbot, tmp_path, make_schema, make_userstats):
    make_schema(10, [{"stat": 1, "bit": 0, "name": "A"}])
    make_userstats(5, 10, {1: {"data": 1, "times": {0: 7}}})
    w = SalaWindow(ctx(tmp_path)[0])
    qtbot.addWidget(w)
    w.open()
    w.skip_key()
    qtbot.waitUntil(lambda: len(w.games.names()) == 1, timeout=3000)
    return w


def test_counts_lead_to_the_trophies_and_back(qtbot, tmp_path, make_schema, make_userstats):
    from guide2achieve.core.tiers import Tier

    w = _with_trophies(qtbot, tmp_path, make_schema, make_userstats)
    w.overview.see_tier.emit(Tier.BRONZE)
    assert w._pages.currentWidget() is w.trophies and w.section() == 0
    w.handle_nav(NavAction.CONFIRM)
    w.handle_nav(NavAction.DOWN)
    w.handle_nav(NavAction.CONFIRM)
    assert w.games.showing_game() and w.games.panel.card_row.api_name == "A"
    w.handle_nav(NavAction.BACK)   # closes the details
    w.handle_nav(NavAction.BACK)   # leaves the game: back to the list, as it was
    assert w._pages.currentWidget() is w.trophies and len(w.trophies.items()) == 2
    w.handle_nav(NavAction.BACK)
    assert w._pages.currentWidget() is w.overview and not w.in_menu()


def test_game_opened_elsewhere_goes_back_to_the_games(qtbot, tmp_path, make_schema, make_userstats):
    from guide2achieve.core.tiers import Tier

    w = _with_trophies(qtbot, tmp_path, make_schema, make_userstats)
    w.overview.see_tier.emit(Tier.BRONZE)
    w.trophies.open_achievement.emit(10, "A")
    w.handle_nav(NavAction.PREV_TAB)
    w.open_game(10)
    w.handle_nav(NavAction.BACK)
    assert w._pages.currentWidget() is w.games and not w.games.showing_game()


def test_sidebar_leaves_the_trophies(qtbot, tmp_path, make_schema, make_userstats):
    from guide2achieve.core.tiers import Tier

    w = _with_trophies(qtbot, tmp_path, make_schema, make_userstats)
    w.overview.see_tier.emit(Tier.BRONZE)
    w._sidebar.itemClicked.emit(w._sidebar.item(0))  # the row is already the current one
    assert w._pages.currentWidget() is w.overview
    w.overview.see_tier.emit(Tier.BRONZE)
    w.handle_nav(NavAction.NEXT_TAB)
    assert w._pages.currentWidget() is w.recent


def test_platinum_count_shows_the_finished_games(qtbot, tmp_path, make_schema, make_userstats):
    from guide2achieve.core.tiers import Tier

    w = _with_trophies(qtbot, tmp_path, make_schema, make_userstats)
    w.overview.see_tier.emit(Tier.PLATINUM)
    assert w._pages.currentWidget() is w.games and w.games.filt == "complete" and w.games.names()
