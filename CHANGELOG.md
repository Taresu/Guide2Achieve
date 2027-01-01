# Changelog

Changes are grouped by version. The project follows [SemVer](https://semver.org/).

## Unreleased

- Opened from a terminal, Ctrl+C closes the app, and Ctrl+Z no longer freezes it with its icon and notifications stuck on the screen.

## 0.5.0 — pre-release

- **New license:** GPL-3.0-only instead of MIT, from this version on. The name and the logo have their own rules in TRADEMARK.md.
- The trophy counts on the Trophy Room's overview are buttons: Gold, Silver and Bronze open those trophies separated by game, with search and three orders; Platinum opens your finished games.
- **Test builds** follow the new `experimental` branch, where everything is tested before a release.
- Bronze, Silver and Gold notifications are almost 30% bigger.
- Closing a notification with the ✕ plays its ending instead of cutting it.
- **Replay the Platinum** of a finished game, from the panel or the game's page in the Trophy Room, with the day it was earned.
- A game finished before you had the app shows its Platinum once, about 30 seconds after you open it, and leaves by itself after 20. It can be turned off in the tray menu.

## 0.4.1 — pre-release

- Security: updating or restarting the app no longer loads Python files, or `uv`, from the folder the app was opened in.
- Security: names from Steam are always shown as plain text, never read as HTML.

## 0.4.0 — pre-release

- New trophy icons for Bronze, Silver, Gold and Platinum, and a new app icon with the gold one.
- New trophy reveal: the trophy appears, opens into a card with the achievement's picture and closes again, with its own entrance and sound for Bronze, Silver and Gold. The card stays for 10 seconds (5 when others wait) and shows the rarity in its color with a bar; the achievement's description is now only in its details.
- Notifications are 40% bigger and the Platinum 25%, and both grow on screens above 1080p.
- New Platinum scene with the story of the game: hours played, days of journey, times opened, the 3 rarest achievements, the first and the last. It stays until you hold B / ○ or Esc, or click the ✕.
- The controller vibrates with Gold and Platinum, stronger for Platinum. It can be turned off in the tray menu.
- **Test trophies** in the tray menu lets you pick the tier; Platinum uses your last game.
- More than 3 trophies waiting become one notification with the count of each tier.
- Notifications return to the top while they are on screen, so a window that opens later doesn't cover them.
- Click a notification, or use the panel shortcut up to 10 seconds after it, to open that achievement's details. The ✕ on the card just closes it. On Linux it also works while a fullscreen game holds the mouse. Clicking can be turned off in the tray menu.

## 0.3.3 — pre-release

- Fixed: **My games** opens on the list of games instead of the last game you looked at.

## 0.3.2 — pre-release

- New **About** window with the version, updates and links, from the tray menu or the Trophy Room (click the version, or F2 / Start in the menu). It works with mouse, keyboard and controller.

## 0.3.1 — pre-release

- The version is shown in the tray (icon tooltip and menu) and at the bottom of the Trophy Room's sidebar, with the build when it isn't a release.

## 0.3.0 — pre-release

- Local log (`guide2achieve.log` in the cache folder) that follows each achievement from detection to display and records errors.
- The panel and the Trophy Room's game page start with the 3 latest unlocks and mark as **New** those not seen yet.
- New Trophy Room overview: the game to continue with its most common missing achievements, platinums within reach and why, recent unlocks and varied rarest ones; cards fit the window and work with the arrows and the controller.
- New **Recent** page in the Trophy Room: unlocked achievements of every game, newest first.
- Each Trophy Room page has its own icon and color in the sidebar.
- The Trophy Room works the same way with keyboard, controller and mouse or remote touch: arrows move, ← or Esc goes to the menu, one click opens, and a bar at the bottom shows what each key or button does and can be clicked.
- The achievement tables of the Trophy Room have aligned columns, titles you can click to sort, and lines between rows.
- New **Friends** page in the Trophy Room: who is playing now and for how long, what each friend played in the last 2 weeks with their achievements and platinums, and the games most friends are playing. It reads Steam only while open and saves none of it.
- New **Compare** page in the Trophy Room: your totals, rarest achievements (games in common or any game) and each game in common next to a friend's, or to anyone's with public game details, by profile link, SteamID or custom name. Hidden achievements you lack stay hidden.
- Spacewar, Valve's test game that has no cover or store page, gets its own little space battle on the Friends page.
- One-command install for Windows and Linux: brings uv and Python if missing, adds the app to the Start or applications menu and opens it. Running it again updates the app.
- Fixed: installing on Linux no longer needs a C compiler (`evdev`, a dependency the app doesn't use, was built from source).
- Fixed: a game page open in the Trophy Room now refreshes when an achievement is unlocked.
- Fixed: the rarity filter was unreadable on some pages of the Trophy Room; it is now dark everywhere, with a clean arrow.

## 0.3.0rc1 — pre-release

- Rarity labels and filters with representative colors, searchable achievement categories, and clearer global percentage ranges.
- Secret achievements conceal their names until revealed, with a subtler outline and clearer instructions.
- Proportional scrollbars with a usable minimum handle size.
- Correct version comparisons for release candidates and final releases.
- Progress counters for countable achievements (`37/100`) in the panel and the Trophy Room: from the count a game publishes to Steam, a curated map, or a count you keep by hand in the achievement's details card. The open panel refreshes when Steam saves the game's stats.
- Achievements whose description names a number show `?/target` when nothing tracks them, hidden ones included (their description stays concealed), with an explanation in the details card and on hover.
- Experimental Windows support: Steam found through the registry, current game from `RunningAppID`, controller through XInput, global hotkey, panel focus over games, and start with the system through the `Run` key.
- Text files are read and written as UTF-8 on every platform.
- CI also runs the tests on Windows.
- Update notice in the tray: releases or test builds of a branch, installed through uv with one click and an automatic restart.

## 0.2.0 — pre-release

- The interface is in English by default; switch to Portuguese (Brazil) from the tray's **Language / Idioma** menu. Numbers and dates follow the language.
- The panel's unlock date is no longer clipped in long languages.
- New README in English, with images rendered by the app itself (`tools/make_readme_media.py`).
- Contribution guide, security policy and code comments in English, plus a guide to adding translations.

## 0.1.0 — pre-release

First version prepared for community feedback.

- Achievement notifications and the Platinum celebration.
- Current game panel with filters, search and keyboard or controller navigation.
- Trophy Room to explore your library and track progress.
- Local reading of Steam data and optional sync through the Steam Web API.
- Original bronze, silver, gold and platinum icons.
- Notifications on top of games in fullscreen or windowed mode.
- Initial support for Linux with X11; Windows and Wayland are not supported yet.

Real sync followed by a restart still needs more validation. See the README for requirements and limitations.
