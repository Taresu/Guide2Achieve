"""Trophy Room window: sidebar, sections, API key and sync (outside games)."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from PySide6.QtCore import QByteArray, QEvent, Qt, Signal
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QPushButton, QStackedWidget, QVBoxLayout,
    QWidget,
)

from guide2achieve import strings
from guide2achieve.app.library_progress import attach_progress
from guide2achieve.app.api_key import delete_key, load_key, save_key
from guide2achieve.app.compare import CompareFeed
from guide2achieve.app.friends import FriendsFeed
from guide2achieve.app.library_sync import LibrarySync, SyncWorker
from guide2achieve.app.version import version_text
from guide2achieve.core.tiers import Tier
from guide2achieve.services.library_db import LibraryDb, db_path
from guide2achieve.services.ratelimit import RateLimiter
from guide2achieve.services.steam_api import SteamApi, SteamApiError
from guide2achieve.steam.account import SteamUser
from guide2achieve.ui.gamepad import NavAction
from guide2achieve.ui.sala.common import BG, STYLE
from guide2achieve.ui.sala.compare_view import CompareView
from guide2achieve.ui.sala.friends_view import FriendsView
from guide2achieve.ui.sala.games_view import GamesView
from guide2achieve.ui.sala.hints import PAGES, UP_DOWN, HintBar
from guide2achieve.ui.sala.missing_view import MissingView
from guide2achieve.ui.sala.next_view import NextView
from guide2achieve.ui.sala.overview import OverviewView
from guide2achieve.ui.sala.recent_view import RecentView
from guide2achieve.ui.sala.sidebar import Sidebar
from guide2achieve.ui.sala.trophies_view import TrophiesView

SYNC_EVERY_S = 6 * 3600
PAGE_STEP = 8
_KEYS = {Qt.Key_Left: NavAction.LEFT, Qt.Key_Right: NavAction.RIGHT, Qt.Key_Up: NavAction.UP,
         Qt.Key_Down: NavAction.DOWN, Qt.Key_Return: NavAction.CONFIRM, Qt.Key_Enter: NavAction.CONFIRM,
         Qt.Key_Escape: NavAction.BACK, Qt.Key_F2: NavAction.REVERSE, Qt.Key_F3: NavAction.SORT,
         Qt.Key_F4: NavAction.REVEAL_ALL}
CARD_W = 620


@dataclass
class SalaContext:
    user: SteamUser
    sdir: Path
    root: Path
    lang: str
    rarity: object
    icons: object
    covers: object
    gamepad: object
    settings: object
    save: Callable[[], None]
    key_path: Path
    api_factory: Callable = SteamApi
    db_factory: Callable[[int], LibraryDb] = field(default=lambda steamid: LibraryDb(db_path(steamid)))
    avatars: object = None  # AvatarCache; None = sem foto (testes)
    progress_map: dict = field(default_factory=dict)  # curated progress map (core/progress.py)
    manual: object = None   # ManualProgress; None = no manual counts
    seen: object = None     # SeenUnlocks shared with the panel; None = memory only
    about: Callable[[], None] | None = None  # opens the About window
    replay: Callable[[object], None] | None = None  # shows the Platinum of a PanelData
    platinum_on: Callable[[], bool] = lambda: False  # a Platinum is on screen


class _KeyCard(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("keycard")
        self.setStyleSheet("#keycard { background: rgba(18,26,52,1); border: 1px solid rgba(255,255,255,0.18);"
                           " border-radius: 14px; } QLabel { color: #eef0f6; }"
                           "QLineEdit { color: #eef0f6; background: rgba(255,255,255,0.08); border: 1px solid"
                           " rgba(255,255,255,0.2); border-radius: 6px; padding: 8px; }"
                           "QPushButton { color: #eef0f6; background: rgba(255,255,255,0.1); border-radius: 8px;"
                           " padding: 8px 14px; }")
        self.setFixedWidth(CARD_W)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(32, 28, 32, 28)
        lay.setSpacing(16)
        self.title = QLabel(f"<h2 style='margin:0'>{strings.KEY_TITLE}</h2>")
        self.status = QLabel(strings.KEY_SAVED_STATUS)
        self.status.setWordWrap(True)
        steps = QLabel(strings.KEY_STEPS)
        steps.setWordWrap(True)
        steps.setTextFormat(Qt.RichText)
        steps.setOpenExternalLinks(True)
        steps.setStyleSheet("font-size: 14px;")
        inner = CARD_W - 64
        steps.setFixedWidth(inner)
        steps.ensurePolished()
        steps.setMinimumHeight(steps.heightForWidth(inner) + 20)  # height from width: no line gets cut
        self.steps = steps
        self.field = QLineEdit()
        self.field.setPlaceholderText(strings.KEY_PLACEHOLDER)
        self.field.setEchoMode(QLineEdit.Password)
        self.message = QLabel("")
        self.message.setWordWrap(True)
        row = QHBoxLayout()
        self.validate = QPushButton(strings.KEY_VALIDATE)
        self.skip = QPushButton(strings.KEY_SKIP)
        self.remove = QPushButton(strings.KEY_REMOVE)
        self.test = QPushButton(strings.KEY_TEST)
        self.change = QPushButton(strings.KEY_CHANGE)
        row.addWidget(self.validate)
        row.addWidget(self.test)
        row.addWidget(self.change)
        row.addWidget(self.skip)
        row.addStretch(1)
        row.addWidget(self.remove)
        for w in (self.title, self.status, steps, self.field, self.message):
            lay.addWidget(w)
        lay.addSpacing(4)
        lay.addLayout(row)


class SalaWindow(QMainWindow):
    _validated = Signal(str, str)  # (key, error kind or "")
    _local_done = Signal()

    def __init__(self, ctx: SalaContext) -> None:
        super().__init__()
        self.ctx = ctx
        self.setWindowTitle(strings.SALA_TITLE)
        self.setMinimumSize(1000, 640)
        self.setStyleSheet(f"QMainWindow, #root {{ background: {BG}; }}" + STYLE)
        self.db = ctx.db_factory(ctx.user.steamid64)
        self._worker: SyncWorker | None = None
        self._limiter = RateLimiter(4.0)  # shared: the sync and the Friends page together stay within it
        self._feed: tuple[str, FriendsFeed] | None = None  # (key, feed)
        self._key_skipped = False
        self._active = False
        self._in_menu = False  # the arrows move in the menu (True) or in the page (False)
        self._pad = False      # last input came from the controller: the command bar shows its buttons
        self.setFocusPolicy(Qt.StrongFocus)
        root = QWidget()
        root.setObjectName("root")
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        self._sidebar = Sidebar(strings.SALA_SECTIONS, f"{strings.APP_NAME} {version_text()}")
        outer.addWidget(self._sidebar)
        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        self._banner = QWidget()
        bl = QHBoxLayout(self._banner)
        bl.setContentsMargins(16, 6, 16, 6)
        self._banner_label = QLabel("")
        self._banner_label.setWordWrap(True)
        self._refresh_btn = QPushButton(strings.SALA_REFRESH)
        self._refresh_btn.setStyleSheet(
            "QPushButton { color: #eef0f6; background: rgba(255,255,255,0.10); border: 1px solid rgba(255,255,255,0.2);"
            " border-radius: 8px; padding: 6px 14px; } QPushButton:hover { background: rgba(255,255,255,0.18); }")
        self._refresh_btn.clicked.connect(lambda: self.start_sync(force=True))
        bl.addWidget(self._banner_label, 1)
        bl.addWidget(self._refresh_btn)
        right.addWidget(self._banner)
        self._outer_stack = QStackedWidget()
        self._key_page = QWidget()
        kl = QVBoxLayout(self._key_page)
        kl.addStretch(1)
        self._key = _KeyCard()
        kl.addWidget(self._key, 0, Qt.AlignHCenter)
        kl.addStretch(1)
        self._key.validate.clicked.connect(lambda: self.submit_key(self._key.field.text()))
        self._key.field.returnPressed.connect(lambda: self.submit_key(self._key.field.text()))
        self._key.skip.clicked.connect(self._leave_key_card)
        self._key.remove.clicked.connect(self.remove_key)
        self._key.change.clicked.connect(lambda: self._set_key_form(True))
        self._key.test.clicked.connect(lambda: self.submit_key(load_key(self.ctx.key_path) or ""))
        self._pages = QStackedWidget()
        self.overview = OverviewView(ctx.icons, ctx.covers, ctx.avatars)
        self.recent = RecentView(ctx.icons)
        self.next = NextView(ctx.icons, ctx.covers)
        self.missing = MissingView(ctx.icons)
        self.games = GamesView(ctx.icons, ctx.covers, seen=ctx.seen, replay=ctx.replay, busy=ctx.platinum_on)
        self.friends = FriendsView(ctx.icons, ctx.covers, ctx.avatars, self._friends_feed)
        self.compare = CompareView(ctx.icons, ctx.covers, ctx.avatars, self._compare_feed)
        self.trophies = TrophiesView(ctx.icons, ctx.covers)  # part of the overview: not in the menu, so it goes last
        self._from_trophies = False  # the open game was reached from there
        for page in (self.overview, self.recent, self.next, self.missing, self.games, self.friends, self.compare,
                     self.trophies):
            self._pages.addWidget(page)
        self._outer_stack.addWidget(self._key_page)
        self._outer_stack.addWidget(self._pages)
        right.addWidget(self._outer_stack, 1)
        self._hints = HintBar()
        self._hints.triggered.connect(self._on_hint)
        right.addWidget(self._hints)
        outer.addLayout(right, 1)
        self.setCentralWidget(root)
        self._sidebar.currentRowChanged.connect(self._on_section)
        if ctx.about is not None:
            self._sidebar.footer_clicked.connect(ctx.about)
        self._sidebar.itemClicked.connect(lambda _i: self._on_page_clicked())
        self.games.view_changed.connect(self._focus_page)
        self._outer_stack.currentChanged.connect(lambda _i: self._focus_page())
        self._sidebar.setCurrentRow(0)
        self.overview.see_all.connect(self._see_all)
        self.overview.see_tier.connect(self._see_tier)
        self.trophies.platinums_requested.connect(lambda: self._see_tier(Tier.PLATINUM))
        self.trophies.back_requested.connect(self._leave_trophies)
        self.trophies.open_achievement.connect(self._open_trophy)
        self.games.left.connect(self._on_game_left)
        for v in (self.overview, self.recent, self.next, self.missing, self.friends, self.compare):
            v.open_game.connect(self.open_game)
        self.friends.compare.connect(self._compare_with)
        self.compare.pick_friend.connect(lambda: self._show_page(self.friends))
        self.compare.view_changed.connect(self._focus_page)
        self.next.hide_game.connect(lambda appid: self.db.set_hidden_next(self.db.hidden_next() | {appid}))
        reveal = bool(getattr(ctx.settings, "reveal_hidden", False))
        self.overview.set_reveal_all(reveal)
        self.compare.set_reveal_all(reveal)
        for v in (self.next, self.missing):
            v.set_reveal_all(reveal)
            v.reveal_all_changed.connect(self._set_reveal_secrets)
        self._validated.connect(self._on_validated)
        self._local_done.connect(self.refresh_from_db)
        ctx.gamepad.nav.connect(self._on_pad_nav)
        self._banner.hide()

    # ---------- abrir / dados ----------
    def open(self) -> None:
        geo = getattr(self.ctx.settings, "sala_geometry", "")
        if geo:
            self.restoreGeometry(QByteArray.fromBase64(geo.encode()))
            self.show()
        else:
            self.showMaximized()
        self.raise_()
        self.activateWindow()
        self.refresh_from_db()
        if load_key(self.ctx.key_path) is None and not self._key_skipped:
            self.show_key_card(allow_remove=False)
        else:
            self._outer_stack.setCurrentWidget(self._pages)
            self.start_sync()

    def refresh_from_db(self) -> None:
        games = [g for g in self.db.games()]
        achs = attach_progress(self.db.achievements(), self.ctx.sdir, self.ctx.user.account_id,
                               self.ctx.progress_map, self.ctx.manual)
        with_ach = [g for g in games if g.total > 0]
        self.overview.set_data((self.db.get_meta("persona") or self.ctx.user.persona, self.db.get_meta("avatar") or ""),
                               with_ach, achs)
        self.next.set_data(with_ach, achs, self.db.hidden_next())
        self.recent.set_rows([a for a in achs if a.unlocked_at is not None])
        self.missing.set_rows(achs)
        self.trophies.set_rows(achs)
        self.games.set_data(games, achs)
        self.friends.set_library(games)
        self.compare.set_library(self.db.get_meta("persona") or self.ctx.user.persona,
                                 self.db.get_meta("avatar") or "", games, achs)

    def game_count(self) -> int:
        return len(self.db.games())

    # ---------- key ----------
    def _set_key_form(self, show: bool) -> None:
        saved = load_key(self.ctx.key_path) is not None
        self._key.status.setVisible(saved and not show)
        self._key.steps.setVisible(show)
        self._key.field.setVisible(show)
        self._key.validate.setVisible(show)
        self._key.test.setVisible(saved and not show)
        self._key.change.setVisible(saved and not show)
        self._key.remove.setVisible(saved)
        self._key.skip.setText(strings.KEY_BACK if saved else strings.KEY_SKIP)
        self._key.title.setText(f"<h2 style='margin:0'>{strings.KEY_SAVED_TITLE}</h2>" if saved and not show
                                else f"<h2 style='margin:0'>{strings.KEY_TITLE}</h2>")
        self._key.message.clear()
        if show:
            self._key.field.setFocus()

    def _leave_key_card(self) -> None:
        if load_key(self.ctx.key_path) is not None:
            self._outer_stack.setCurrentWidget(self._pages)
        else:
            self.skip_key()

    def show_key_card(self, allow_remove: bool = True, invalid: bool = False) -> None:
        saved = allow_remove and load_key(self.ctx.key_path) is not None
        self._outer_stack.setCurrentWidget(self._key_page)
        self._set_key_form(not saved or invalid)

    def key_card_visible(self) -> bool:
        return self._outer_stack.currentWidget() is self._key_page

    def key_message(self) -> str:
        return self._key.message.text()

    def submit_key(self, key: str) -> None:
        key = key.strip()
        if not key:
            return
        self._key.message.setText(strings.KEY_CHECKING)

        def check() -> None:
            try:
                self.ctx.api_factory(key, self.ctx.user.steamid64, self.ctx.lang).owned_games()
                self._emit_safely(self._validated, key, "")
            except SteamApiError as e:
                self._emit_safely(self._validated, key, e.kind)
            except Exception:
                self._emit_safely(self._validated, key, "network")

        threading.Thread(target=check, daemon=True, name="g2a-key").start()

    def _on_validated(self, key: str, kind: str) -> None:
        if kind in ("", "profile_private"):
            save_key(key, self.ctx.key_path)
            self._key.field.clear()
            self._outer_stack.setCurrentWidget(self._pages)
            self.start_sync(force=True)
            if kind:
                self._show_banner(strings.PROFILE_PRIVATE)
            return
        if kind == "invalid_key" and load_key(self.ctx.key_path) is not None:
            self._set_key_form(True)
        self._key.message.setText(strings.KEY_INVALID if kind == "invalid_key" else strings.KEY_NETWORK)

    def skip_key(self) -> None:
        self._key_skipped = True
        self._outer_stack.setCurrentWidget(self._pages)
        self._show_banner(strings.KEY_MISSING_BANNER)
        self._sync_local()

    def remove_key(self) -> None:
        delete_key(self.ctx.key_path)
        self.show_key_card(allow_remove=False)

    # ---------- sync ----------
    def _sync_local(self) -> None:
        sync = LibrarySync(None, self.db, self.ctx.rarity, self.ctx.sdir, self.ctx.user.account_id, root=self.ctx.root,
                           lang=self.ctx.lang)

        def run() -> None:
            try:
                sync.sync_local_only()
            except Exception:
                pass
            self._emit_safely(self._local_done)

        threading.Thread(target=run, daemon=True, name="g2a-local").start()

    def refresh_local(self) -> None:
        """Called when the detector sees an unlock: updates the database without waiting for a sync."""
        self._sync_local()

    def start_sync(self, force: bool = False) -> None:
        key = load_key(self.ctx.key_path)
        if key is None:
            self._sync_local()
            return
        last = self.db.get_meta("last_full_sync")
        if not force and last and time.time() - int(last) < SYNC_EVERY_S:
            self._sync_local()
            return
        if self._worker is not None and self._worker.is_running():
            return
        api = self.ctx.api_factory(key, self.ctx.user.steamid64, self.ctx.lang)
        sync = LibrarySync(api, self.db, self.ctx.rarity, self.ctx.sdir, self.ctx.user.account_id, root=self.ctx.root,
                           lang=self.ctx.lang, limiter=self._limiter)
        self._worker = SyncWorker(sync)
        self._worker.progress.connect(self._on_sync_progress)  # a method (not a lambda): Qt disconnects it if the window dies
        self._worker.finished.connect(self._on_sync_finished)
        self._show_banner(strings.SALA_SYNCING.format(done=0, total="?"))
        self._worker.start()

    def _on_sync_progress(self, done: int, total: int) -> None:
        self._show_banner(strings.SALA_SYNCING.format(done=done, total=total))

    def _emit_safely(self, signal, *args) -> None:
        try:
            signal.emit(*args)
        except RuntimeError:  # window already destroyed while the thread was working
            pass

    def _on_sync_finished(self, report) -> None:
        self.refresh_from_db()
        if report.error_kind == "profile_private":
            self._show_banner(strings.PROFILE_PRIVATE)
        elif report.error_kind == "invalid_key":
            self.show_key_card(allow_remove=True, invalid=True)
            self._key.message.setText(strings.KEY_INVALID)
        elif report.error_kind:
            self._show_banner(strings.KEY_NETWORK)
        else:
            self._banner.hide()

    def _show_banner(self, text: str) -> None:
        self._banner_label.setText(text)
        self._banner.show()

    def banner_text(self) -> str:
        return self._banner_label.text() if not self._banner.isHidden() else ""

    # ---------- navigation ----------
    def section(self) -> int:
        return self._sidebar.currentRow()

    def _show_page(self, page: QWidget) -> None:
        self._set_in_menu(False)
        self._sidebar.setCurrentRow(self._pages.indexOf(page))

    def open_game(self, appid: int) -> None:
        self._from_trophies = False
        if appid not in {g.appid for g in self.games._all}:
            self.refresh_from_db()  # sync just finished: the grid doesn't have the game yet
        self._show_page(self.games)
        self.games.open_game(appid)
        self._focus_page()

    # ---------- trophies of a tier ----------
    def _see_tier(self, tier: Tier) -> None:
        if tier is Tier.PLATINUM:
            self.games.set_filter("complete")
            self._show_page(self.games)
            return
        self.trophies.show_tier(tier)
        self._show_trophies()

    def _show_trophies(self) -> None:
        self._from_trophies = False
        self._sidebar.setCurrentRow(self._pages.indexOf(self.overview))
        self._pages.setCurrentWidget(self.trophies)
        self._set_in_menu(False)
        self._focus_page()

    def _leave_trophies(self) -> None:
        self._pages.setCurrentWidget(self.overview)
        self._focus_page()

    def _open_trophy(self, appid: int, api_name: str) -> None:
        self.open_game(appid)
        self.games.panel.show_achievement(api_name)
        self._from_trophies = True

    def _on_game_left(self) -> None:
        if self._from_trophies:
            self._show_trophies()

    def _friends_feed(self) -> FriendsFeed | None:
        """None without a key. The same feed is kept while the key is: coming back to the page is instant."""
        key = load_key(self.ctx.key_path)
        if key is None:
            self._feed = None
            return None
        if self._feed is None or self._feed[0] != key:
            api = self.ctx.api_factory(key, self.ctx.user.steamid64, self.ctx.lang)
            self._feed = (key, FriendsFeed(api, self._limiter))
        return self._feed[1]

    def _compare_feed(self, target: tuple[str, str]) -> CompareFeed | None:
        """`target` as in app/compare.py; None without a key."""
        key = load_key(self.ctx.key_path)
        if key is None:
            return None
        api = self.ctx.api_factory(key, self.ctx.user.steamid64, self.ctx.lang)
        return CompareFeed(api, target, str(self.ctx.user.steamid64), self.db.achievements(), self.ctx.rarity,
                           self._limiter)

    def _compare_with(self, steamid: str) -> None:
        self._show_page(self.compare)
        self.compare.compare(("id", steamid))

    def _set_reveal_secrets(self, on: bool) -> None:
        """The choice to show hidden achievements is shared by both lists and kept between sessions."""
        self.ctx.settings.reveal_hidden = on
        self.ctx.save()
        for v in (self.overview, self.next, self.missing, self.compare):
            v.set_reveal_all(on)

    def _see_all(self, which: str) -> None:
        if which == "recent":
            self._show_page(self.recent)
        elif which == "rarest":
            self.missing.filt, self.missing.sort, self.missing.descending = "unlocked", "percent", False
            self.missing._refresh()
            self._show_page(self.missing)
        else:
            self.games.set_filter("in_progress")
            self._show_page(self.games)

    def handle_nav(self, action: NavAction) -> None:
        if self.key_card_visible():
            return
        if action in (NavAction.PREV_TAB, NavAction.NEXT_TAB):
            step = -1 if action is NavAction.PREV_TAB else 1
            self._sidebar.setCurrentRow((self.section() + step) % self._sidebar.count())
            return
        if self._in_menu:
            if action in (NavAction.UP, NavAction.DOWN):
                row = self.section() + (-1 if action is NavAction.UP else 1)
                self._sidebar.setCurrentRow(max(0, min(row, self._sidebar.count() - 1)))
            elif action in (NavAction.RIGHT, NavAction.CONFIRM):
                self._set_in_menu(False)
                self._pages.currentWidget().nav_enter()
            elif action is NavAction.REVERSE and self.ctx.about is not None:
                self.ctx.about()
            return
        page = self._pages.currentWidget()
        if not page.handle_nav(action) and action in (NavAction.LEFT, NavAction.BACK):
            if page is self.trophies:
                self._leave_trophies()
            else:
                self._set_in_menu(True)
        self._update_hints()

    def in_menu(self) -> bool:
        return self._in_menu

    def _set_in_menu(self, on: bool) -> None:
        self._in_menu = on
        self._sidebar.set_nav_focus(on)
        page = self._pages.currentWidget()
        if on:
            page.nav_leave()
        elif page is not self.overview:  # its first card is highlighted only once the arrows are used
            page.nav_enter()
        self._focus_page()

    def _on_page_clicked(self) -> None:
        if self._pages.currentWidget() is self.games:
            self.games.show_grid()
        elif self._pages.currentWidget() is self.trophies:  # the overview's row is already the current one
            self._pages.setCurrentIndex(self.section())
        self._set_in_menu(False)

    def _on_section(self, row: int) -> None:
        self._from_trophies = False
        self._pages.setCurrentIndex(row)
        page = self._pages.currentWidget()
        if page is not self.games:
            self.games.show_grid()  # coming back shows the list, not the last game seen
        if self._in_menu:
            page.nav_leave()
        elif page is not self.overview:
            page.nav_enter()
        self._focus_page()

    def _focus_page(self) -> None:
        """Keys go to this window, or to the game page while one is open."""
        self._hints.setVisible(not self.key_card_visible())
        if not self.key_card_visible():
            game = self._pages.currentWidget() is self.games and self.games.showing_game() and not self._in_menu
            (self.games.panel if game else self).setFocus()
        self._update_hints()

    def _update_hints(self) -> None:
        if self._in_menu:
            hints = [(UP_DOWN, strings.NAV_CHOOSE_PAGE), ((NavAction.CONFIRM,), strings.NAV_ENTER)]
            if self.ctx.about is not None:
                hints.append(((NavAction.REVERSE,), strings.NAV_ABOUT))
        else:
            page = self._pages.currentWidget()
            game = page is self.trophies or (page in (self.games, self.compare) and page.showing_game())
            hints = [*self._pages.currentWidget().nav_hints(),
                     ((NavAction.BACK,), strings.NAV_BACK if game else strings.NAV_MENU), (PAGES, strings.NAV_PAGES)]
        self._hints.set_hints(hints, self._pad)

    def _on_hint(self, action: NavAction) -> None:
        self.handle_nav(action)
        self._focus_page()

    def _on_pad_nav(self, action) -> None:
        if self._active and self.isVisible():
            self._pad = True
            self.handle_nav(action)
            self._update_hints()

    def set_active(self, active: bool) -> None:
        self._active = active
        self.ctx.gamepad.set_nav(active, grab=False)  # outside games: navigate without grabbing the controller

    def changeEvent(self, e) -> None:  # noqa: N802
        if e.type() == QEvent.ActivationChange:
            self.set_active(self.isActiveWindow())
        super().changeEvent(e)

    def keyPressEvent(self, e) -> None:  # noqa: N802
        if e.modifiers() & Qt.ControlModifier and e.key() in (Qt.Key_Tab, Qt.Key_Backtab):
            self.handle_nav(NavAction.PREV_TAB if e.key() == Qt.Key_Backtab or e.modifiers() & Qt.ShiftModifier
                            else NavAction.NEXT_TAB)
            return
        page = self._pages.currentWidget()
        if self.key_card_visible():
            super().keyPressEvent(e)
        elif e.key() == Qt.Key_F and e.modifiers() & Qt.ControlModifier and hasattr(page, "focus_search"):
            page.focus_search()
        elif e.key() == Qt.Key_Escape and self.focusWidget() is not self:
            self._focus_page()  # leaves the search field or a filter first
        elif e.key() in _KEYS:
            self._pad = False
            self.handle_nav(_KEYS[e.key()])
            self._update_hints()
        elif e.key() in (Qt.Key_PageUp, Qt.Key_PageDown) and not self._in_menu:
            for _ in range(PAGE_STEP):
                self.handle_nav(NavAction.UP if e.key() == Qt.Key_PageUp else NavAction.DOWN)
        else:
            super().keyPressEvent(e)

    def closeEvent(self, e) -> None:  # noqa: N802
        if self._worker is not None:
            self._worker.cancel()
        self.friends.stop()
        self.compare.stop()
        self.ctx.settings.sala_geometry = bytes(self.saveGeometry().toBase64()).decode()
        self.ctx.save()
        self.set_active(False)
        super().closeEvent(e)
