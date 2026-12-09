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
    tray.icon.activated.emit(QSystemTrayIcon.Context)  # botão direito: o próprio Qt abre o menu
    assert len(opened) == 1


def test_panel_menu_items_call_callbacks(qtbot, monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    calls = []
    tray = Tray(Settings(), lambda: None, _Stub(), _Stub(), _Stub(),
                open_panel=lambda: calls.append("open"), record_combo=lambda: calls.append("rec"))
    acts = {a.text(): a for a in tray._menu.actions()}
    labels = [a.text() for a in tray._menu.actions() if a.text()]
    assert labels.index("Open panel") < labels.index("Test notification")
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
    assert labels[-2:] == ["Restart", "Quit"]
    next(a for a in tray._menu.actions() if a.text() == "Restart").trigger()
    assert calls == ["r"]


def test_tray_has_sala_and_key_items(qtbot, monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    calls = []
    tray = Tray(Settings(), lambda: None, _Stub(), _Stub(), _Stub(),
                open_sala=lambda: calls.append("sala"), open_key=lambda: calls.append("key"))
    acts = {a.text(): a for a in tray._menu.actions()}
    acts["Trophy Room"].trigger()
    acts["Steam key…"].trigger()
    assert calls == ["sala", "key"]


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
