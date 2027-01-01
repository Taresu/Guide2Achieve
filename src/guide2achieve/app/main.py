"""Entry point: builds the detector, caches, queue and tray."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox, QSystemTrayIcon

from guide2achieve import strings
from guide2achieve.app.controller import Controller
from guide2achieve.app.api_key import key_path
from guide2achieve.app.instance import acquire_single_instance
from guide2achieve.app.log import LOG_NAME, setup_logging
from guide2achieve.app.version import version_text
from guide2achieve.app.panel_controller import PanelController, combo_pauses_game
from guide2achieve.app.panel_data import load_panel_data, pick_appid
from guide2achieve.core.journey import build_journey
from guide2achieve.core.progress import ManualProgress, default_map_path, load_progress_map
from guide2achieve.app.privacy import clear_pending_data, schedule_data_removal
from guide2achieve.app.autostart import autostart_command, is_autostart, set_autostart
from guide2achieve.app.restart import is_restart, restart_app
from guide2achieve.app.settings import Settings, cache_dir, config_dir
from guide2achieve.app.startup_trace import record_startup_stage
from guide2achieve.app.update_manager import UpdateManager
from guide2achieve.app.platinum_surprise import FILE_NAME as PLATINUMS_FILE, STAY, PlatinumSurprise, SeenPlatinums
from guide2achieve.app.seen_unlocks import FILE_NAME, SeenUnlocks
from guide2achieve.app.terminal import handle_terminal_keys
from guide2achieve.app.tray import Tray, no_update_note, should_announce_running, trophy_icon
from guide2achieve.core.detector import StatsDiffer
from guide2achieve.services.icons import AvatarCache, CoverCache, IconCache
from guide2achieve.services.rarity import RarityCache
from guide2achieve.steam.account import current_user, steam_language
from guide2achieve.steam.paths import find_steam_root, game_name, stats_dir
from guide2achieve.steam.playtime import game_sessions, playtime_minutes
from guide2achieve.steam.running import running_games
from guide2achieve.ui.combo_dialog import ComboDialog
from guide2achieve.ui.game_pause import GamePauser
from guide2achieve.ui.gamepad import GamepadWatcher
from guide2achieve.ui.hotkey import GlobalHotkey
from guide2achieve.ui.notice import show_notice
from guide2achieve.ui.panel import PanelWindow
from guide2achieve.ui.sala.window import SalaContext, SalaWindow
from guide2achieve.steam.schema import AchievementDef, load_schema, schema_path
from guide2achieve.ui.overlay import NotificationQueue
from guide2achieve.ui.about import AboutDialog
from guide2achieve.ui.rumble import Rumble
from guide2achieve.ui.sound import SoundPlayer, assets_dir
from guide2achieve.ui.watcher import StatsWatcher

log = logging.getLogger(__name__)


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


def first_run_text(platform: str = sys.platform) -> str:
    if platform == "win32":
        return strings.FIRST_RUN + "\n\n" + strings.FIRST_RUN_TRAY_WINDOWS
    return strings.FIRST_RUN


def main() -> int:
    record_startup_stage("creating_application")
    app = QApplication(sys.argv)
    app.setApplicationName(strings.APP_NAME)
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(trophy_icon())

    settings_path = config_dir() / "settings.json"
    settings = Settings.load(settings_path)
    strings.set_language(settings.language)

    # on restart, wait for the previous instance to release the lock
    lock = acquire_single_instance(config_dir() / "instance.lock", wait_ms=8000 if is_restart() else 100)
    if lock is None:
        record_startup_stage("already_running")
        show_notice(strings.APP_NAME, strings.ALREADY_RUNNING)
        return 0

    try:
        cleared = clear_pending_data(config_dir(), cache_dir())
    except OSError:
        show_notice(strings.APP_NAME, strings.PRIVACY_CLEAR_FAILED, warning=True)
        return 1
    setup_logging(cache_dir() / LOG_NAME)  # after the lock (one writer) and the data removal (it deletes the log)
    if cleared:
        show_notice(strings.APP_NAME, strings.PRIVACY_CLEAR_DONE)

    def save() -> None:
        settings.save(settings_path)

    if not settings.privacy_notice_seen:
        record_startup_stage("showing_privacy_notice")
        show_notice(strings.PRIVACY_NOTICE_TITLE, strings.PRIVACY_FIRST_RUN)
        settings.privacy_notice_seen = True
        save()

    record_startup_stage("checking_steam")
    root = find_steam_root()
    user = current_user(root) if root else None
    if root is None or user is None:
        record_startup_stage("steam_not_found")
        show_notice(strings.STEAM_NOT_FOUND_TITLE, strings.STEAM_NOT_FOUND, warning=True)
        return 1

    if not settings.first_run_done:
        record_startup_stage("showing_first_run_notice")
        show_notice(strings.FIRST_RUN_TITLE, first_run_text())
        settings.first_run_done = True
        save()

    sdir = stats_dir(root)
    differ = StatsDiffer(sdir, user.account_id, make_schema_loader(sdir))
    record_startup_stage("reading_steam_stats")
    differ.prime()

    cdir = cache_dir()
    sound = SoundPlayer(assets_dir() / "sounds", volume=settings.volume, muted=not settings.sound_enabled)
    gamepad = GamepadWatcher(settings.pad_combo)
    rumble = Rumble(gamepad.active_devices, enabled=settings.vibration_enabled)
    queue = NotificationQueue(sound, rumble=rumble, gamepad=gamepad)
    queue.clickable = settings.click_details
    controller = Controller(queue, RarityCache(cdir), IconCache(cdir), steam_language(),
                            enabled=settings.notifications_enabled,
                            name_for=lambda appid: game_name(root, appid), journey_for=lambda appid: story_of(appid))
    watcher = StatsWatcher(differ, sdir)
    watcher.events.connect(controller.handle)
    watcher.start()
    log.info("app started: version=%s, notifications=%s, sound=%s", version_text(), settings.notifications_enabled, settings.sound_enabled)

    # ---- current game panel ----
    rarity = RarityCache(cdir)
    lang = steam_language()
    progress_map = load_progress_map(default_map_path())
    manual = ManualProgress(config_dir() / "manual_progress.json")

    def load_current():
        newest_first = [appid for appid, _start in reversed(running_games())]
        picked = pick_appid(sdir, user.account_id, newest_first)
        if picked is None:
            return None
        return load_game(*picked)

    def load_game(appid: int, is_running: bool):
        return load_panel_data(root, sdir, user.account_id, appid, is_running, rarity, lang,
                               progress_map=progress_map, manual=manual)

    def story_of(appid: int):
        return tell(load_game(appid, False))

    def tell(game):
        """In the controller's thread: reads Steam's files and may download three pictures."""
        appid, sessions, icons = game.appid, game_sessions(root, game.appid), IconCache(cdir)
        minutes = playtime_minutes(root, user.account_id, appid, sessions.open_since if sessions else None)
        return game.game, build_journey(game.rows, minutes, sessions, lambda icon: icons.path_for(appid, icon))

    def last_game() -> int | None:
        picked = pick_appid(sdir, user.account_id, [appid for appid, _start in reversed(running_games())])
        return picked[0] if picked is not None else None

    def replay(game) -> None:
        """Asked for by the player: with what is on screen, as the Trophy Room knows games this computer doesn't."""
        if panel.isVisible():  # back to the game: the button that closes the Platinum would close the panel too
            panel.close_panel()
        controller.replay(game.appid, lambda: tell(game))

    seen_platinums = SeenPlatinums(cdir / PLATINUMS_FILE)
    queue.platinum_shown.connect(seen_platinums.mark)

    def surprise_on() -> bool:
        return settings.platinum_surprise and settings.notifications_enabled

    def surprise(appid: int) -> None:
        if surprise_on() and not seen_platinums.has(appid):
            controller.replay(appid, lambda: story_of(appid), stay=STAY)

    opened_games = PlatinumSurprise(running_games, wanted=lambda: surprise_on() and queue.current is None)
    opened_games.due.connect(surprise)

    seen = SeenUnlocks(cdir / FILE_NAME)
    panel = PanelWindow(IconCache(cdir), manual=manual, seen=seen)
    panel.replay_requested.connect(replay)
    pauser = GamePauser(settings.pause_key, enabled=settings.pause_game, hold_ms=settings.pause_hold_ms)
    sala_box: dict = {}  # SalaWindow is created only when first opened

    def sala_active() -> bool:
        w = sala_box.get("w")
        return w is not None and w.isVisible() and w.isActiveWindow()

    panel_ctl = PanelController(panel, load_current, gamepad, pauser=pauser,
                                running=lambda: bool(running_games()), blocked=sala_active,
                                load_app=lambda appid: load_game(appid, appid in dict(running_games())),
                                recent=queue.take_recent)
    queue.opened.connect(panel_ctl.open_achievement)
    gamepad.combo_pressed.connect(lambda: panel_ctl.toggle(skip_pause=combo_pauses_game(settings.pad_combo),
                                                            recent=True))
    watcher.stats_changed.connect(panel_ctl.stats_changed)

    hotkey = GlobalHotkey(settings.panel_hotkey)
    hotkey.pressed.connect(panel_ctl.key_pressed)
    hotkey.activated.connect(panel_ctl.key_released)
    hotkey.start()  # without a global hotkey (Linux without X) the panel still opens from the controller and the tray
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

    # ---- Trophy Room — outside games only ----
    covers = CoverCache(cdir)

    def get_sala() -> SalaWindow:
        if "w" not in sala_box:
            ctx = SalaContext(user=user, sdir=sdir, root=root, lang=lang, rarity=rarity, icons=IconCache(cdir),
                              covers=covers, gamepad=gamepad, settings=settings, save=save, key_path=key_path(),
                              avatars=AvatarCache(cdir), progress_map=progress_map, manual=manual, seen=seen,
                              about=open_about, replay=replay, platinum_on=queue.has_platinum)
            sala_box["w"] = SalaWindow(ctx)
        return sala_box["w"]

    def open_sala() -> None:
        get_sala().open()

    def open_key() -> None:
        w = get_sala()
        w.open()
        w.show_key_card(allow_remove=True)

    def sala_from_panel() -> None:
        panel.close_panel()
        open_sala()

    panel.open_sala_requested.connect(sala_from_panel)
    # unlock detected: the collection stays current without waiting for a sync
    watcher.events.connect(lambda _evs: sala_box["w"].refresh_local() if "w" in sala_box else None)

    # after an update the app runs from another interpreter: keep "start with the system" pointing at it
    if settings.autostart and is_autostart():
        set_autostart(True, command=autostart_command())

    updates = UpdateManager(settings, save)

    about_box: dict = {}  # created only when first opened

    def open_about() -> None:
        if "w" not in about_box:
            about_box["w"] = AboutDialog(version_text(updates.installed), updates, tray.install_update, gamepad,
                                         fixed_note="" if updates.enabled else no_update_note())
        about_box["w"].open()

    def clear_local_data() -> None:
        if QMessageBox.question(None, strings.PRIVACY_CLEAR_TITLE, strings.PRIVACY_CLEAR_CONFIRM,
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return
        try:
            schedule_data_removal(config_dir())
        except OSError:
            QMessageBox.warning(None, strings.APP_NAME, strings.PRIVACY_CLEAR_FAILED)
            return
        QApplication.quit()

    tray = Tray(settings, save, controller, queue, sound,
                open_panel=lambda: panel_ctl.toggle(skip_pause=True), record_combo=record_combo, pauser=pauser,
                restart=restart_app, open_sala=open_sala, open_key=open_key, updates=updates,
                clear_local_data=clear_local_data, about=open_about, rumble=rumble,
                test_platinum=lambda: controller.demo_platinum(last_game),
                pictures=lambda: IconCache(cdir).downloaded(lambda appid: schema_path(sdir, appid).is_file()))
    record_startup_stage("creating_tray")
    tray.show()
    if should_announce_running(restarting=is_restart()):
        tray.announce_running()
    record_startup_stage("tray_shown" if QSystemTrayIcon.isSystemTrayAvailable() else "tray_shown_but_no_system_tray")
    updates.start()
    opened_games.start()
    app.aboutToQuit.connect(gamepad.stop)
    app.aboutToQuit.connect(hotkey.stop)
    app.aboutToQuit.connect(queue.shutdown)
    app.aboutToQuit.connect(opened_games.stop)
    app.aboutToQuit.connect(panel_ctl.shutdown)
    app.aboutToQuit.connect(controller.shutdown)
    app.aboutToQuit.connect(lock.unlock)
    app.aboutToQuit.connect(lambda: record_startup_stage("quitting"))
    handle_terminal_keys(QApplication.quit)
    wake = QTimer(app)  # Python only hears a signal while it runs: this lets it, whatever else is idle
    wake.timeout.connect(lambda: None)
    wake.start(500)
    code = app.exec()
    record_startup_stage(f"exited_{code}")
    return code


if __name__ == "__main__":
    sys.exit(main())
