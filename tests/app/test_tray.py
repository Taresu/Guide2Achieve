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
    assert labels.index("Abrir painel") < labels.index("Testar notificação")
    acts["Abrir painel"].trigger()
    acts["Gravar atalho do controle…"].trigger()
    assert calls == ["open", "rec"]


def test_pause_toggle_updates_settings_and_pauser(qtbot, monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    from guide2achieve.ui.game_pause import GamePauser

    s = Settings()
    pauser = GamePauser("esc", send=lambda k: None)
    saved = []
    tray = Tray(s, lambda: saved.append(1), _Stub(), _Stub(), _Stub(), open_panel=lambda: None, pauser=pauser)
    act = next(a for a in tray._menu.actions() if a.text() == "Pausar o jogo ao abrir o painel")
    assert act.isChecked()
    act.trigger()
    assert s.pause_game is False and pauser.enabled is False and saved


def test_restart_item_calls_callback(qtbot, monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    calls = []
    tray = Tray(Settings(), lambda: None, _Stub(), _Stub(), _Stub(), restart=lambda: calls.append("r"))
    labels = [a.text() for a in tray._menu.actions() if a.text()]
    assert labels[-2:] == ["Reiniciar", "Sair"]
    next(a for a in tray._menu.actions() if a.text() == "Reiniciar").trigger()
    assert calls == ["r"]


def test_tray_has_sala_and_key_items(qtbot, monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    calls = []
    tray = Tray(Settings(), lambda: None, _Stub(), _Stub(), _Stub(),
                open_sala=lambda: calls.append("sala"), open_key=lambda: calls.append("key"))
    acts = {a.text(): a for a in tray._menu.actions()}
    acts["Sala de Troféus"].trigger()
    acts["Chave da Steam…"].trigger()
    assert calls == ["sala", "key"]
