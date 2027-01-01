"""Periodic update checks and installing updates in the background (see updater.py)."""

from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Signal

from guide2achieve.app import updater
from guide2achieve.app.updater import STABLE, TESTING, Installed, Update
from guide2achieve.services.http import HttpGet, http_get

FIRST_CHECK_MS = 60_000                 # let the app settle after starting
INTERVAL_MS = {STABLE: 6 * 3600_000,    # releases are rare
               TESTING: 15 * 60_000}    # test builds: near real time, within GitHub's 60 requests/hour


TEST_BRANCH = "experimental"  # where every change is tested before it reaches main
# merged and deleted on GitHub: whoever followed them now follows the test branch
RETIRED_BRANCHES = {"feat/windows", "feat/recent-unlocks", "feat/show-version", "feat/about", "feat/trophy-reveal",
                    "fix/my-games-list", "fix/security-0.4.1"}


def resolve_channel(settings, installed: Installed) -> bool:
    """Fills in the channel and branch from how the app was installed. Returns True if anything changed."""
    changed = False
    if not settings.update_channel:
        settings.update_channel = TESTING if installed.branch or installed.sha else STABLE
        changed = True
    if not settings.update_branch:
        settings.update_branch = installed.branch or TEST_BRANCH
        changed = True
    unused_main = settings.update_channel == STABLE and settings.update_branch == "main"  # the default until 0.4.1
    if settings.update_branch in RETIRED_BRANCHES or unused_main:
        settings.update_branch = TEST_BRANCH
        changed = True
    return changed


class UpdateManager(QObject):
    available = Signal(object)    # Update
    up_to_date = Signal(bool)     # manual check?
    failed = Signal(str, bool)    # error, manual check?
    installed_ok = Signal()       # helper started: quit so it can reinstall and restart the app
    install_failed = Signal(str)

    def __init__(self, settings, save: Callable[[], None], installed: Installed | None = None,
                 get: HttpGet = http_get, apply: Callable = updater.start_update,
                 first_ms: int = FIRST_CHECK_MS, error_file: Path | None = None) -> None:
        super().__init__()
        self.settings = settings
        self._save = save
        self.installed = installed if installed is not None else updater.installed()
        self._get = get
        self._apply = apply
        if error_file is None:
            from guide2achieve.app.settings import config_dir

            error_file = config_dir() / "update_error.txt"
        self.error_file = error_file
        self.update: Update | None = None
        self._busy = False
        if resolve_channel(settings, self.installed):
            save()
        self._timer = QTimer(self)
        self._timer.timeout.connect(lambda: self.check(manual=False))
        self._first_ms = first_ms

    @property
    def enabled(self) -> bool:
        return self.installed.can_update

    def start(self) -> None:
        self._report_last_error()
        if self.enabled:
            QTimer.singleShot(self._first_ms, lambda: self.check(manual=False))
            self._timer.start(INTERVAL_MS[self.settings.update_channel])

    def _report_last_error(self) -> None:
        """The helper writes why an update failed; show it once, on the next start."""
        try:
            error = self.error_file.read_text(encoding="utf-8").strip()
            self.error_file.unlink()
        except OSError:
            return
        if error:
            QTimer.singleShot(0, lambda: self.install_failed.emit(error))

    def set_channel(self, channel: str) -> None:
        if channel == self.settings.update_channel:
            return
        self.settings.update_channel = channel
        self._save()
        self.update = None
        self._timer.setInterval(INTERVAL_MS[channel])
        self.check(manual=False)

    # ---- checking ----
    def check(self, manual: bool = False) -> None:
        if not self.enabled or self._busy:
            return
        threading.Thread(target=self._check, args=(manual,), daemon=True, name="g2a-update-check").start()

    def check_now(self, manual: bool = False) -> None:
        """Synchronous version (tests)."""
        self._check(manual)

    def _check(self, manual: bool) -> None:
        s = self.settings
        try:
            if s.update_channel == TESTING:
                current = self.installed.sha or s.testing_sha
                head, upd = updater.check_testing(s.update_branch, current, self._get)
                if not current:
                    # installed from a branch zip: the build running now is (almost certainly) the branch head
                    s.testing_sha = head
                    self._save()
            else:
                upd = updater.check_stable(self.installed.version, self._get)
        except Exception as e:  # offline, rate limited, GitHub changed its answer…
            self.failed.emit(str(e) or type(e).__name__, manual)
            return
        self.update = upd
        if upd is None:
            self.up_to_date.emit(manual)
        else:
            self.available.emit(upd)

    # ---- installing ----
    def install(self, update: Update | None = None) -> None:
        update = update or self.update
        if update is None or self._busy:
            return
        self._busy = True
        threading.Thread(target=self._install, args=(update,), daemon=True, name="g2a-update-install").start()

    def _install(self, update: Update) -> None:
        try:
            error = self._apply(update, self.error_file)
        except Exception as e:
            error = str(e) or type(e).__name__
        if error:
            self._busy = False
            self.install_failed.emit(error)
            return
        # a commit-pinned install records its commit in direct_url.json, so testing_sha isn't needed
        self.installed_ok.emit()
