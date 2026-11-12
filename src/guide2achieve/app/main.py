"""Ponto de entrada: monta detector, caches, fila e bandeja."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication, QMessageBox

from guide2achieve import strings
from guide2achieve.app.controller import Controller
from guide2achieve.app.instance import acquire_single_instance
from guide2achieve.app.panel_controller import PanelController, combo_pauses_game
from guide2achieve.app.panel_data import load_panel_data, pick_appid
from guide2achieve.app.restart import is_restart, restart_app
from guide2achieve.app.settings import Settings, cache_dir, config_dir
from guide2achieve.app.tray import Tray, trophy_icon
from guide2achieve.core.detector import StatsDiffer
from guide2achieve.services.icons import IconCache
from guide2achieve.services.rarity import RarityCache
from guide2achieve.steam.account import current_user, steam_language
from guide2achieve.steam.paths import find_steam_root, game_name, stats_dir
from guide2achieve.steam.running import running_games
from guide2achieve.ui.combo_dialog import ComboDialog
from guide2achieve.ui.game_pause import GamePauser
from guide2achieve.ui.gamepad import GamepadWatcher
from guide2achieve.ui.hotkey import GlobalHotkey
from guide2achieve.ui.panel import PanelWindow
from guide2achieve.steam.schema import AchievementDef, load_schema, schema_path
from guide2achieve.ui.overlay import NotificationQueue
from guide2achieve.ui.sound import SoundPlayer, assets_dir
from guide2achieve.ui.watcher import StatsWatcher


def make_schema_loader(sdir: Path):
    cache: dict[int, tuple[int, list[AchievementDef]]] = {}

    def schema_for(appid: int) -> list[AchievementDef]:
        path = schema_path(sdir, appid)
        mtime = path.stat().st_mtime_ns  # FileNotFoundError → detector adia
        hit = cache.get(appid)
        if hit and hit[0] == mtime:
            return hit[1]
        defs = load_schema(path, appid)
        cache[appid] = (mtime, defs)
        return defs

    return schema_for


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(strings.APP_NAME)
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(trophy_icon())

    # num reinício, espera a instância anterior liberar a trava
    lock = acquire_single_instance(config_dir() / "instance.lock", wait_ms=8000 if is_restart() else 100)
    if lock is None:
        QMessageBox.information(None, strings.APP_NAME, strings.ALREADY_RUNNING)
        return 0

    root = find_steam_root()
    user = current_user(root) if root else None
    if root is None or user is None:
        QMessageBox.warning(None, strings.STEAM_NOT_FOUND_TITLE, strings.STEAM_NOT_FOUND)
        return 1

    settings_path = config_dir() / "settings.json"
    settings = Settings.load(settings_path)

    def save() -> None:
        settings.save(settings_path)

    if not settings.first_run_done:
        QMessageBox.information(None, strings.FIRST_RUN_TITLE, strings.FIRST_RUN)
        settings.first_run_done = True
        save()

    sdir = stats_dir(root)
    differ = StatsDiffer(sdir, user.account_id, make_schema_loader(sdir))
    differ.prime()

    cdir = cache_dir()
    sound = SoundPlayer(assets_dir() / "sounds", volume=settings.volume, muted=not settings.sound_enabled)
    queue = NotificationQueue(sound)
    controller = Controller(queue, RarityCache(cdir), IconCache(cdir), steam_language(),
                            enabled=settings.notifications_enabled,
                            name_for=lambda appid: game_name(root, appid))
    watcher = StatsWatcher(differ, sdir)
    watcher.events.connect(controller.handle)
    watcher.start()

    # ---- painel do jogo atual (plano 2) ----
    rarity = RarityCache(cdir)
    lang = steam_language()

    def load_current():
        newest_first = [appid for appid, _start in reversed(running_games())]
        picked = pick_appid(sdir, user.account_id, newest_first)
        if picked is None:
            return None
        return load_panel_data(root, sdir, user.account_id, picked[0], picked[1], rarity, lang)

    gamepad = GamepadWatcher(settings.pad_combo)
    panel = PanelWindow(IconCache(cdir), settings.reveal_hidden)
    pauser = GamePauser(settings.pause_key, enabled=settings.pause_game)
    panel_ctl = PanelController(panel, load_current, gamepad, pauser=pauser)
    gamepad.combo_pressed.connect(lambda: panel_ctl.toggle(skip_pause=combo_pauses_game(settings.pad_combo)))

    def on_reveal_all(value: bool) -> None:
        settings.reveal_hidden = value
        save()

    panel.reveal_all_changed.connect(on_reveal_all)
    hotkey = GlobalHotkey(settings.panel_hotkey)
    hotkey.activated.connect(lambda: panel_ctl.toggle())
    hotkey.start()  # sem X/pynput o painel ainda abre pelo controle e pela bandeja
    gamepad.start()

    dialogs: list[ComboDialog] = []

    def record_combo() -> None:
        dlg = ComboDialog(gamepad)

        def on_recorded(combo: list[int]) -> None:
            settings.pad_combo = combo
            gamepad.set_combo(combo)
            save()

        dlg.recorded.connect(on_recorded)
        dlg.finished.connect(lambda _r: dialogs.remove(dlg) if dlg in dialogs else None)
        dialogs.append(dlg)
        dlg.show()

    tray = Tray(settings, save, controller, queue, sound,
                open_panel=lambda: panel_ctl.toggle(skip_pause=True), record_combo=record_combo, pauser=pauser,
                restart=restart_app)
    tray.show()
    app.aboutToQuit.connect(gamepad.stop)
    app.aboutToQuit.connect(hotkey.stop)
    app.aboutToQuit.connect(panel_ctl.shutdown)
    app.aboutToQuit.connect(controller.shutdown)
    app.aboutToQuit.connect(lock.unlock)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
