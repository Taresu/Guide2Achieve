from PySide6.QtWidgets import QSystemTrayIcon

from guide2achieve.app.settings import Settings
from guide2achieve.app.tray import Tray


class _Stub:
    def __getattr__(self, name):
        return lambda *a, **k: None


def test_left_click_opens_menu(qtbot, monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    tray = Tray(Settings(), lambda: None, _Stub(), _Stub(), _Stub())
    opened = []
    monkeypatch.setattr(tray._menu, "popup", lambda pos: opened.append(pos))
    tray.icon.activated.emit(QSystemTrayIcon.Trigger)
    assert len(opened) == 1
    tray.icon.activated.emit(QSystemTrayIcon.Context)  # right click: Qt itself opens the menu
    assert len(opened) == 1


def test_panel_menu_items_call_callbacks(qtbot, monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    calls = []
    tray = Tray(Settings(), lambda: None, _Stub(), _Stub(), _Stub(),
                open_panel=lambda: calls.append("open"), record_combo=lambda: calls.append("rec"))
    acts = {a.text(): a for a in tray._menu.actions()}
    labels = [a.text() for a in tray._menu.actions() if a.text()]
    assert labels.index("Open panel") < labels.index("Test trophies")
    acts["Open panel"].trigger()
    acts["Record controller shortcut…"].trigger()
    assert calls == ["open", "rec"]


def test_pause_toggle_updates_settings_and_pauser(qtbot, monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    from guide2achieve.ui.game_pause import GamePauser

    s = Settings()
    pauser = GamePauser("esc", send=lambda k: None)
    saved = []
    tray = Tray(s, lambda: saved.append(1), _Stub(), _Stub(), _Stub(), open_panel=lambda: None, pauser=pauser)
    act = next(a for a in tray._menu.actions() if a.text() == "Pause the game when opening the panel")
    assert act.isChecked()
    act.trigger()
    assert s.pause_game is False and pauser.enabled is False and saved


def test_restart_item_calls_callback(qtbot, monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    calls = []
    tray = Tray(Settings(), lambda: None, _Stub(), _Stub(), _Stub(), restart=lambda: calls.append("r"))
    labels = [a.text() for a in tray._menu.actions() if a.text()]
    assert labels[-3:] == ["Restart", "Privacy notice…", "Quit"]
    next(a for a in tray._menu.actions() if a.text() == "Restart").trigger()
    assert calls == ["r"]


def test_tray_has_sala_and_key_items(qtbot, monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    calls = []
    tray = Tray(Settings(), lambda: None, _Stub(), _Stub(), _Stub(),
                open_sala=lambda: calls.append("room"), open_key=lambda: calls.append("key"))
    acts = {a.text(): a for a in tray._menu.actions()}
    acts["Trophy Room"].trigger()
    acts["Steam key…"].trigger()
    assert calls == ["room", "key"]


def test_privacy_menu_opens_notice(qtbot, monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    opened = []
    monkeypatch.setattr("webbrowser.open", lambda url: opened.append(url))
    tray = Tray(Settings(), lambda: None, _Stub(), _Stub(), _Stub())
    next(a for a in tray._menu.actions() if a.text() == "Privacy notice…").trigger()
    assert opened == ["https://github.com/Taresu/Guide2Achieve/blob/main/PRIVACY.md"]


def test_clear_data_menu_calls_handler(qtbot, monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    called = []
    tray = Tray(Settings(), lambda: None, _Stub(), _Stub(), _Stub(), clear_local_data=lambda: called.append(True))
    next(a for a in tray._menu.actions() if a.text() == "Remove local data…").trigger()
    assert called == [True]


def test_language_menu_saves_choice_and_restarts(qtbot, monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    settings, saved, restarted = Settings(), [], []
    tray = Tray(settings, lambda: saved.append(settings.language), _Stub(), _Stub(), _Stub(),
                restart=lambda: restarted.append(True))
    assert tray.language_actions["en"].isChecked()
    tray.language_actions["pt-BR"].trigger()
    assert settings.language == "pt-BR" and saved == ["pt-BR"] and restarted == [True]
    tray.set_language("pt-BR")  # same language: nothing to do
    assert restarted == [True]


def test_update_appears_on_the_menu_and_installs(qtbot, monkeypatch, tmp_path):
    import json

    from guide2achieve.app.update_manager import UpdateManager
    from guide2achieve.app.updater import Installed

    monkeypatch.setenv("HOME", str(tmp_path))
    s = Settings()
    s.testing_sha = "a" * 40
    installs = []
    updates = UpdateManager(s, lambda: None, Installed("0.2.0", branch="feat/x"),
                            get=lambda url: json.dumps({"sha": "b" * 40}).encode(),
                            apply=lambda upd, err: installs.append(upd.ref) or "",
                            error_file=tmp_path / "e.txt")
    tray = Tray(s, lambda: None, _Stub(), _Stub(), _Stub(), updates=updates)
    balloons, quits = [], []
    monkeypatch.setattr(tray.icon, "showMessage", lambda *a: balloons.append(a[1]))
    monkeypatch.setattr("guide2achieve.app.tray.QApplication.quit", lambda: quits.append(1))
    assert not tray.update_action.isVisible()
    assert tray.channel_actions["testing"].isChecked()
    assert tray.channel_actions["testing"].text() == "Test builds (feat/x)"
    updates.check_now()
    updates.check_now()  # same version found again: no second balloon
    assert tray.update_action.isVisible() and tray.update_action.text() == "Update to bbbbbbb and restart"
    assert balloons == ["Guide2Achieve bbbbbbb is available. Open the tray menu to update."]
    tray.update_action.trigger()
    qtbot.waitUntil(lambda: quits == [1], timeout=2000)
    assert installs == ["b" * 40]


def test_development_install_shows_how_to_update(qtbot, monkeypatch, tmp_path):
    from guide2achieve.app.update_manager import UpdateManager
    from guide2achieve.app.updater import Installed

    monkeypatch.setenv("HOME", str(tmp_path))
    updates = UpdateManager(Settings(), lambda: None, Installed("0", editable=True), error_file=tmp_path / "e")
    tray = Tray(Settings(), lambda: None, _Stub(), _Stub(), _Stub(), updates=updates)
    sub = next(a.menu() for a in tray._menu.actions() if a.menu() and a.text() == "Updates")
    assert [a.text() for a in sub.actions()] == ["Development install: runs the code in the project folder. Use Restart after changing it."]


def test_portable_install_shows_manual_update_instructions(qtbot, monkeypatch, tmp_path):
    import sys
    from guide2achieve.app.update_manager import UpdateManager
    from guide2achieve.app.updater import Installed

    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    updates = UpdateManager(Settings(), lambda: None, Installed("0", editable=True), error_file=tmp_path / "e")
    tray = Tray(Settings(), lambda: None, _Stub(), _Stub(), _Stub(), updates=updates)
    sub = next(a.menu() for a in tray._menu.actions() if a.menu() and a.text() == "Updates")
    assert [a.text() for a in sub.actions()] == ["Portable build: download a newer build to update."]


def test_announce_running_only_on_manual_windows_start():
    from guide2achieve.app.tray import should_announce_running

    assert should_announce_running("win32", ["guide2achieve"], restarting=False)
    assert not should_announce_running("win32", ["guide2achieve", "--autostart"], restarting=False)
    assert not should_announce_running("win32", ["guide2achieve"], restarting=True)
    assert not should_announce_running("linux", ["guide2achieve"], restarting=False)


def test_announce_running_shows_where_the_icon_is(qtbot, monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    tray = Tray(Settings(), lambda: None, _Stub(), _Stub(), _Stub())
    shown = []
    monkeypatch.setattr(tray.icon, "showMessage", lambda *a: shown.append(a))
    tray.announce_running()
    from guide2achieve import strings
    assert shown and shown[0][1] == strings.TRAY_RUNNING


def test_first_run_text_explains_hidden_tray_on_windows():
    from guide2achieve import strings
    from guide2achieve.app.main import first_run_text

    assert first_run_text("win32") == strings.FIRST_RUN + "\n\n" + strings.FIRST_RUN_TRAY_WINDOWS
    assert first_run_text("linux") == strings.FIRST_RUN


def test_test_menu_shows_the_chosen_trophy(qtbot):
    from types import SimpleNamespace

    from guide2achieve.app.settings import Settings
    from guide2achieve.app.tray import Tray
    from guide2achieve.core.tiers import Tier

    shown = []
    tray = Tray(Settings(), lambda: None, None, SimpleNamespace(enqueue=lambda n: shown.append(n.tier)), None)
    assert [a.text() for a in tray.test_actions.values()] == ["Bronze", "Silver", "Gold", "Platinum"]
    for action in tray.test_actions.values():
        action.trigger()
    assert shown == [Tier.BRONZE, Tier.SILVER, Tier.GOLD, Tier.PLATINUM]


def test_vibration_toggle_updates_settings_and_rumble(qtbot):
    from types import SimpleNamespace

    from guide2achieve.app.settings import Settings
    from guide2achieve.app.tray import Tray

    s, rumble, saved = Settings(), SimpleNamespace(enabled=True), []
    tray = Tray(s, lambda: saved.append(1), None, None, None, rumble=rumble)
    act = next(a for a in tray._menu.actions() if a.text() == "Vibrate the controller")
    assert act.isChecked()
    act.trigger()
    assert s.vibration_enabled is False and rumble.enabled is False and saved


def _picture(path, color):
    from PySide6.QtGui import QColor, QImage

    img = QImage(64, 64, QImage.Format_RGB32)
    img.fill(QColor(color))
    img.save(str(path))
    return path


def test_test_trophies_show_an_achievement_picture_in_color(qtbot, tmp_path):
    from guide2achieve.core.tiers import Tier

    shown = []
    queue = type("Q", (_Stub,), {"enqueue": lambda self, n: shown.append(n)})()
    locked, won = _picture(tmp_path / "gray.png", "#777777"), _picture(tmp_path / "color.png", "#c03020")
    tray = Tray(Settings(), lambda: None, _Stub(), queue, _Stub(), pictures=lambda: [locked, won])
    for tier in (Tier.BRONZE, Tier.PLATINUM):
        tray.test_actions[tier].trigger()
    assert [n.icon_path for n in shown] == [won, None]  # a platinum is the trophy itself


def test_test_trophies_work_before_any_picture_was_downloaded(qtbot):
    from guide2achieve.core.tiers import Tier

    shown = []
    queue = type("Q", (_Stub,), {"enqueue": lambda self, n: shown.append(n)})()
    Tray(Settings(), lambda: None, _Stub(), queue, _Stub(), pictures=lambda: []).test_actions[Tier.GOLD].trigger()
    assert shown[0].icon_path is None


def test_click_option_is_saved_and_applied(qtbot):
    settings, saved = Settings(), []
    queue = type("Q", (_Stub,), {})()
    tray = Tray(settings, lambda: saved.append(1), _Stub(), queue, _Stub())
    act = next(a for a in tray._menu.actions() if a.text() == "Click a notification to see its details")
    assert act.isChecked()
    act.trigger()
    assert settings.click_details is False and queue.clickable is False and saved == [1]


def test_test_platinum_uses_the_story_of_a_game(qtbot):
    from guide2achieve.core.tiers import Tier

    asked = []
    queue = type("Q", (), {"enqueue": lambda self, n: asked.append(n)})()
    tray = Tray(Settings(), lambda: None, _Stub(), queue, _Stub(), pictures=lambda: [], test_platinum=lambda: asked.append("story"))
    tray.test_actions[Tier.PLATINUM].trigger()
    assert asked == ["story"]


def test_trophies_in_the_test_menu_are_no_taller_than_the_words(qtbot):
    tray = Tray(Settings(), lambda: None, _Stub(), _Stub(), _Stub(), pictures=lambda: [])
    for act in tray.test_actions.values():
        assert act.icon().pixmap(20, 20).height() == 16  # desktops ask for 20 or more; the trophy fills 3/4 of it


def test_platinum_surprise_option_is_saved(qtbot):
    settings, saved = Settings(), []
    tray = Tray(settings, lambda: saved.append(1), _Stub(), _Stub(), _Stub())
    act = next(a for a in tray._menu.actions() if a.text() == "Show the Platinum when opening a finished game")
    assert act.isChecked()
    act.trigger()
    assert settings.platinum_surprise is False and saved == [1]
