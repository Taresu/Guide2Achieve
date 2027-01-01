"""Integrated flows with synthetic data; never touches the Steam account or network."""

import json
import os
import subprocess
import sys
from urllib.parse import parse_qs, urlparse

from guide2achieve.app.controller import Controller
from guide2achieve.core.detector import StatsDiffer
from guide2achieve.services.http import HttpError
from guide2achieve.services.steam_api import SteamApi
from guide2achieve.ui.overlay import NotificationQueue
from guide2achieve.ui.platinum import PlatinumScene
from guide2achieve.ui.toast import TrophyToast
from guide2achieve.ui.sala.window import SalaWindow
from guide2achieve.ui.watcher import StatsWatcher
from tests.helpers import FakeIcons
from tests.ui.sala.test_window import Rarity, ctx


def test_key_sync_403_and_reopen_persisted_library(qtbot, tmp_path):
    requests = []

    def steam_response(url):
        parsed = urlparse(url)
        query = parse_qs(parsed.query)
        requests.append((parsed.path, query.get("appid", [None])[0]))
        if "GetOwnedGames" in parsed.path:
            data = {"response": {"games": [
                {"appid": 1, "name": "Beta", "rtime_last_played": 900},
                {"appid": 2, "name": "Game", "rtime_last_played": 900},
            ]}}
        elif "GetPlayerSummaries" in parsed.path:
            data = {"response": {"players": [{"steamid": "1", "personaname": "Jogador"}]}}
        elif "GetSchemaForGame" in parsed.path:
            if query["appid"] == ["1"]:
                raise HttpError(403, b'{"game":{}}')
            data = {"game": {"availableGameStats": {"achievements": [
                {"name": "A", "displayName": "Achievement", "description": "Test"}
            ]}}}
        elif "GetPlayerAchievements" in parsed.path:
            data = {"playerstats": {"success": True, "achievements": [
                {"apiname": "A", "achieved": 1, "unlocktime": 42}
            ]}}
        else:
            raise AssertionError("Endpoint inesperado")
        return json.dumps(data).encode()

    context, _ = ctx(tmp_path)
    context.api_factory = lambda key, steamid, lang: SteamApi(key, steamid, lang, get=steam_response)
    window = SalaWindow(context)
    qtbot.addWidget(window)
    window.open()
    assert window.key_card_visible()
    window.submit_key("  TEST-KEY  ")
    qtbot.waitUntil(lambda: window._worker is not None, timeout=5000)
    worker = window._worker
    qtbot.waitUntil(lambda: not worker.is_running(), timeout=10000)
    qtbot.waitUntil(lambda: not window.banner_text(), timeout=3000)

    assert window.isVisible() and not window.key_card_visible()
    assert context.key_path.read_text() == "TEST-KEY"
    assert {g.appid: (g.total, g.unlocked) for g in window.db.games()} == {1: (0, 0), 2: (1, 1)}
    assert any("GetSchemaForGame" in path and appid == "1" for path, appid in requests)
    assert any("GetPlayerAchievements" in path and appid == "2" for path, appid in requests)
    assert window.db.get_meta("last_full_sync") is not None
    window.close()
    window.db.close()

    # Another process checks that the key and database survived the end of the Qt session.
    script = """from pathlib import Path
from guide2achieve.app.api_key import load_key
from guide2achieve.services.library_db import LibraryDb
import sys
assert load_key(Path(sys.argv[1])) == 'TEST-KEY'
db = LibraryDb(Path(sys.argv[2]))
assert [(g.appid, g.total, g.unlocked) for g in db.games()] == [(1, 0, 0), (2, 1, 1)]
db.close()
"""
    db_file = tmp_path / f"lib-{context.user.steamid64}.sqlite3"
    result = subprocess.run([sys.executable, "-c", script, str(context.key_path), str(db_file)],
                            capture_output=True, text=True, timeout=10, env=os.environ.copy())
    assert result.returncode == 0, result.stderr

    reopened = SalaWindow(context)
    qtbot.addWidget(reopened)
    reopened.open()
    assert reopened.isVisible() and not reopened.key_card_visible()
    assert reopened.game_count() == 2
    reopened.close()


def test_new_achievement_reaches_trophy_then_platinum_overlay(qtbot, tmp_path, make_userstats, defs3):
    initial = {1: {"data": 0b011, "times": {0: 9900, 1: 9900}}}
    make_userstats(5, 10, initial)
    differ = StatsDiffer(tmp_path, 5, lambda _appid: defs3, now=lambda: 10000)
    differ.prime()
    queue = NotificationQueue(None, speed=20, keyboard=False)
    controller = Controller(queue, Rarity(), FakeIcons(), "english", name_for=lambda _: "Game")
    watcher = StatsWatcher(differ, tmp_path, poll_ms=50)
    watcher.events.connect(controller.handle)
    watcher.start()
    try:
        make_userstats(5, 10, {1: {"data": 0b111, "times": {0: 9900, 1: 9900, 2: 9995}}})
        qtbot.waitUntil(lambda: isinstance(queue.current, TrophyToast), timeout=3000)
        assert queue.current.n.title == "Ach 2"
        qtbot.waitUntil(lambda: isinstance(queue.current, PlatinumScene), timeout=5000)
        assert queue.current.n.headline == "Game"
        queue.current.request_close()
        qtbot.waitUntil(lambda: queue.current is None and queue.pending() == 0, timeout=5000)
    finally:
        watcher.stop()
        controller.shutdown()
