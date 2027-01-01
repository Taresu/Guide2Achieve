"""How long and how often a game was played, from Steam's own local files. Nothing is written."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import vdf

from guide2achieve.steam.account import _get_ci

_LINE = re.compile(r"\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\] (.*)")
_PROCESS = re.compile(r"AppID (\d+) (adding|no longer tracking) PID (\d+)")
HANDOVER = 60  # seconds: a launcher that closes as the game opens


@dataclass(frozen=True)
class Sessions:
    since: int              # when the log begins
    count: int
    open_since: int | None  # the session still going on


def game_sessions(root: Path, appid: int) -> Sessions | None:
    """Steam logs the processes of each game on this computer."""
    since, count, live, started, ended = None, 0, set(), None, None
    for name in ("gameprocess_log.previous.txt", "gameprocess_log.txt"):
        try:
            lines = (root / "logs" / name).read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            m = _LINE.match(line)
            if m is None:
                continue
            try:
                at = int(datetime.fromisoformat(m[1]).timestamp())
            except ValueError:
                continue
            since = at if since is None else since
            if m[2].startswith("Client version"):  # Steam started again
                live.clear()
                continue
            p = _PROCESS.match(m[2])
            if p is None or int(p[1]) != appid:
                continue
            if p[2] == "adding":
                if not live and (ended is None or at - ended > HANDOVER):
                    count, started = count + 1, at
                live.add(p[3])
            else:
                live.discard(p[3])
                ended = at
    return None if since is None else Sessions(since, count, started if live else None)


def playtime_minutes(root: Path, account_id: int, appid: int, open_since: int | None = None,
                     now: float | None = None) -> int | None:
    """Steam's count, plus the part of the current session it hasn't saved yet."""
    try:
        with (root / "userdata" / str(account_id) / "config" / "localconfig.vdf").open(encoding="utf-8", errors="replace") as f:
            node = vdf.load(f)
        for key in ("UserLocalConfigStore", "Software", "Valve", "Steam", "apps", str(appid)):
            node = _get_ci(node, key) or {}
        minutes, saved = int(_get_ci(node, "Playtime")), int(_get_ci(node, "LastPlayed", 0))
    except (OSError, SyntaxError, ValueError, TypeError, AttributeError):
        return None
    if open_since is not None:
        minutes += max(0, int((time.time() if now is None else now) - max(open_since, saved))) // 60
    return minutes
