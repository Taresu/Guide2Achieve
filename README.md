<p align="center">
  <img alt="Guide2Achieve: bronze, silver, gold and platinum trophies" src="docs/media/banner.png" width="100%">
</p>

<p align="center">
  <a href="https://github.com/Taresu/Guide2Achieve/actions/workflows/ci.yml"><img src="https://github.com/Taresu/Guide2Achieve/actions/workflows/ci.yml/badge.svg" alt="Tests"></a>
  <a href="https://github.com/Taresu/Guide2Achieve/releases"><img src="https://img.shields.io/github/v/release/Taresu/Guide2Achieve?include_prereleases&sort=semver&label=release" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/platform-Linux%20%28X11%29%20%C2%B7%20Windows%20%28experimental%29-5b6ee1" alt="Platform: Linux with X11, Windows (experimental)">
  <a href="LICENSE"><img src="https://img.shields.io/github/license/Taresu/Guide2Achieve" alt="License: GPL-3.0"></a>
</p>

<p align="center">
  <strong>Every Steam achievement you unlock becomes a trophy, right on top of your game.</strong><br>
  Bronze, silver or gold by global rarity. A Platinum moment, with the story of your game, when you hit 100%.
</p>

> **Status: Pre-release · Active development**
>
> Guide2Achieve is usable on Linux and actively evolving. Windows support is experimental: it has been tested on Windows 11 with a real game and needs more real-world testing.

<p align="center">
  <img src="docs/media/notification.gif" alt="A gold trophy bursts in over a game and opens into a card with the achievement; then the Platinum scene shows the story of the finished game: hours, days, rarest achievements" width="720">
</p>

<p align="center">
  <a href="#-quest-log-getting-started">Get started</a> ·
  <a href="#-trophy-tiers">Trophy tiers</a> ·
  <a href="#-in-game-panel">In-game panel</a> ·
  <a href="#-controls">Controls</a> ·
  <a href="#-trophy-room">Trophy Room</a> ·
  <a href="#-hidden-achievements-faq">FAQ</a>
</p>

---

## 📜 Quest log (Getting started)

Your first run, as a list of achievements. Rarity is made up; the steps are real.

| | Achievement | How to unlock | Readers |
|:-:|---|---|--:|
| <img align="absmiddle" src="src/guide2achieve/assets/trophies/bronze.png" width="60" alt="Bronze"> | **First Steps** | Install and run it (below) | 94.2% |
| <img align="absmiddle" src="src/guide2achieve/assets/trophies/silver.png" width="60" alt="Silver"> | **Trophy Hunter** | Unlock any Steam achievement and watch the trophy pop | 61.7% |
| <img align="absmiddle" src="src/guide2achieve/assets/trophies/source_gold.png" width="60" alt="Gold"> | **Librarian** | Add your Steam Web API key and open the Trophy Room | 12.3% |
| <img align="absmiddle" src="src/guide2achieve/assets/trophies/platinum.png" width="60" alt="Platinum"> | **Platinum** | [Open an issue](https://github.com/Taresu/Guide2Achieve/issues), send a [pull request linked to it](CONTRIBUTING.md#commits-and-pull-requests) and get your contribution merged | 0.8% |

**First Steps** is one command. It works on Windows (experimental) and Linux, with Steam open and signed in.

#### 🪟 Windows

Open the Start menu, type `PowerShell`, open it, paste this line and press Enter:

```powershell
irm https://raw.githubusercontent.com/Taresu/Guide2Achieve/main/install.ps1 | iex
```

The trophy appears next to the clock, behind the **^** arrow. Drag it onto the taskbar to keep it visible.

#### 🐧 Linux

Needs an X11 session (Wayland isn't supported yet). Paste this in a terminal:

```bash
curl -LsSf https://raw.githubusercontent.com/Taresu/Guide2Achieve/main/install.sh | sh
```

**What the command does:** installs [uv](https://docs.astral.sh/uv/) (which brings Python) if missing, installs the latest release for your user only, adds Guide2Achieve to the Start or applications menu, and opens it. Read it first if you like: [install.ps1](install.ps1), [install.sh](install.sh). Run it again to update or repair; the tray menu also offers updates.

<details>
<summary>Uninstall</summary>

Turn off **Start with the system** in the tray menu and quit the app. Then:

```powershell
# Windows
uv tool uninstall guide2achieve
del "$([Environment]::GetFolderPath('Programs'))\Guide2Achieve.lnk"
```

```bash
# Linux
uv tool uninstall guide2achieve
rm ~/.local/share/applications/guide2achieve.desktop
```

</details>

<details>
<summary>Run from the source code (development)</summary>

Needs Git and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/Taresu/Guide2Achieve.git
cd Guide2Achieve
uv sync
uv run guide2achieve
```

A source checkout never updates itself: run `git pull`, then use **Restart** in the tray menu. `uv tool install --editable .` makes `guide2achieve` run from any folder.

</details>

<details>
<summary>Portable build for Windows (no uv, no automatic updates)</summary>

Open the latest successful [Windows build in GitHub Actions](https://github.com/Taresu/Guide2Achieve/actions/workflows/ci.yml?query=branch%3Amain), download the `Guide2Achieve-Windows-portable` artifact, extract the ZIP, and run `Guide2Achieve.exe` inside the extracted folder. GitHub requires a signed-in account to download workflow artifacts. Keep the extracted files together. Portable builds do not update automatically: download a newer artifact to update.

**Check where a download came from:** each build is attested by GitHub, so you can confirm that a ZIP or executable was built by this repository's workflow and was not changed after: `gh attestation verify Guide2Achieve-Windows-portable.zip -R Taresu/Guide2Achieve` (also works on `Guide2Achieve.exe`). The attestations are listed under [Attestations](https://github.com/Taresu/Guide2Achieve/attestations).

**If it doesn't start:** `%LOCALAPPDATA%\Guide2Achieve\startup-status.log` records the last startup stage; if an error occurs, `startup-error.log` may contain diagnostic details. Review files for private information before sharing them.

</details>

---

### 🚀 Once it's running

The app lives in the system tray. Right-click the trophy icon for **Test trophies** (pick Bronze, Silver, Gold or Platinum), sound, controller vibration, start with the system, and **Language / Idioma** (English or Português).

Want to know more about a trophy that just popped? Click its card, or use the panel shortcut while it is on screen or up to 10 seconds later: the panel opens on that achievement. The ✕ on the card just closes it. Only the open card takes clicks, everything around it still goes to the game (a game that holds the mouse gets the click on the card too), and the tray menu can turn clicking off. When more than 3 trophies are waiting, they come as one notification with the count of each tier.

**The Platinum** waits for you: it tells the hours you played, the days from the first achievement to the last, your rarest achievements and how many times you opened the game, then stays until you hold **B / ○** or **Esc** for a second, or click its ✕. Without a controller or a keyboard the app can listen to, it closes by itself after 30 seconds. All of it comes from Steam's files on your computer. Steam keeps no count of openings, so that number comes from its local log and only appears when the log covers the whole journey.

Finished a game before you had the app? Its Platinum shows once, about 30 seconds after you open the game, and leaves by itself after 20 (the tray menu can turn this off). To see it again whenever you want, use **Replay the Platinum** in the panel or on the game's page in the Trophy Room.

Notifications use the Steam files already on your computer and don't need a Steam Web API key. The app also downloads public achievement percentages and icons from Steam. A key is optional: it lets the Trophy Room retrieve your profile, games and achievement progress through the Steam Web API, subject to your Steam privacy settings.

**Updates:** installed with the command above (or from a zip through `uv`), the app checks GitHub and offers **Update to … and restart** in the tray menu. Under **Updates** you pick **Releases** or **Test builds** (the latest commit of the `experimental` branch, where changes are tested before a release, checked every 15 minutes). An install from a branch zip follows that branch's test builds. A source checkout (`uv run`, `uv tool install --editable`) and the Windows portable build never update themselves.

---

### 🔧 How it works on each system

| | Linux | Windows |
|---|---|---|
| **Finds Steam** | `~/.steam/steam`, `~/.local/share/Steam` or the Flatpak folder | Registry (`HKCU\Software\Valve\Steam`), falling back to `C:\Program Files (x86)\Steam` |
| **Current game** | Steam's `reaper SteamLaunch AppId=…` process | `RunningAppID` value Steam writes to the registry |
| **Controller** | Joystick devices (`/dev/input/js*`); captured exclusively while the panel is open, so the game doesn't get the buttons | XInput (Xbox and compatible controllers, or any controller with Steam Input on); no exclusive capture, so the game also gets the buttons |
| **Keyboard shortcut and auto-pause** | Through the X11 session | Keyboard hook and `SendInput` |
| **Start with the system** | `~/.config/autostart/guide2achieve.desktop` | `Guide2Achieve` value under `HKCU\...\CurrentVersion\Run`, run with `pythonw` (no console window) |
| **Settings file** | `~/.config/Guide2Achieve/settings.json` | `%LOCALAPPDATA%\Guide2Achieve\settings.json` |

---

## 🏆 Trophy tiers

Each achievement's global unlock rate decides its tier. Rarer means shinier.

| | Tier | Global unlock rate | Hunter points |
|:-:|---|---|--:|
| <img align="absmiddle" src="src/guide2achieve/assets/trophies/bronze.png" width="68" alt=""> | **Bronze** | 30% or more | 15 |
| <img align="absmiddle" src="src/guide2achieve/assets/trophies/silver.png" width="68" alt=""> | **Silver** | 10% to 30% | 30 |
| <img align="absmiddle" src="src/guide2achieve/assets/trophies/source_gold.png" width="68" alt=""> | **Gold** | under 10% | 90 |
| <img align="absmiddle" src="src/guide2achieve/assets/trophies/platinum.png" width="76" alt=""> | **Platinum** | 100% of a game | 300 |

Points add up to your **hunter level** in the Trophy Room. Each notification also shows a rarity label: Common, Rare (under 50%), Very rare (under 15%) or Ultra rare (under 5%).

---

## 📋 In-game panel

Open your current game's achievements on top of it:

### <kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>A</kbd> &nbsp;or&nbsp; 🎮 <kbd>Select</kbd> + <kbd>Y</kbd>

- Your 3 latest unlocks on top, with **NEW** on those you haven't seen yet
- Bronze → Silver → Gold, easiest first
- Filter: All, Locked, Unlocked, Hidden
- Search that ignores accents and case
- Hidden achievements stay hidden until you reveal them
- Opening the panel pauses the game, and closing it resumes play
- Each achievement links to Steam guides, YouTube and a web search
- Countable achievements show how far you are (`37/100`), updated while you play

---

### 🎮 Controls

Controller buttons go by position, so the same button works on Xbox, PlayStation and other controllers.

| | Action | ⌨️ Keyboard | 🎮 Controller |
|:-:|---|:-:|:-:|
| ↕️ | **Move** | <kbd>↑</kbd> <kbd>↓</kbd> | D-pad or left stick |
| ✅ | **Confirm** (collapse section, reveal hidden, open guides) | <kbd>Enter</kbd> or click | <kbd>▼</kbd> bottom · A / ✕ |
| ❌ | **Close** | <kbd>Esc</kbd> | <kbd>▶</kbd> right · B / ○ |
| 🔀 | **Switch filter** | <kbd>Tab</kbd> / <kbd>Shift</kbd> + <kbd>Tab</kbd> | <kbd>LB</kbd> / <kbd>RB</kbd> |
| 🔢 | **Sort** | <kbd>F3</kbd> | <kbd>◀</kbd> left · X / □ |
| 🔃 | **Reverse order** | <kbd>F2</kbd> | <kbd>Start</kbd> |
| 👁️ | **Reveal all hidden** | <kbd>F4</kbd> | <kbd>▲</kbd> top · Y / △ |
| 🔎 | **Search** | just type | — |
| 🔢 | **Count by hand** (achievement details) | **−1** / **+1** in the details card, or <kbd>←</kbd> <kbd>→</kbd> on the list | **−1** / **+1** in the details card |

**Progress counters:** when a game publishes the count to Steam, the panel shows it (`37/100`) and updates it as soon as Steam saves it. Some games keep the count only inside their own save file (The Witcher 3, for example); for those, keep your own count with **−1** / **+1** in the achievement's details card. A count you keep is marked ✎, is saved only on your computer and is cleared when the achievement unlocks. When nothing tracks an achievement but its description names a number (*Have 1,000,000,000 coins*), the panel shows the target as `?/1 billion (10⁹)`; hover over it or press **?** in the details card to see why. You can count by hand targets up to 100; larger ones (*Bake 1 decillion cookies*) only show the target. Hidden achievements show their counter too, while the description stays concealed until you reveal it: a puzzle to solve. A few games come with known targets in [`progress_map.json`](src/guide2achieve/assets/progress_map.json); add more through a pull request.

**Windows and controllers:** Windows can't capture the controller exclusively, so the game also receives the buttons you press in the panel (for example, ▼ can select an option in the game's pause menu). To count by hand on Windows, the keyboard or mouse is safer.

**Your own combo:** record a controller shortcut (2 to 4 buttons) with **Record controller shortcut…** in the tray. The keyboard shortcut isn't blocked, so the game also receives it; change it with `panel_hotkey` in the [settings file](#-how-it-works-on-each-system).

**Auto-pause:** with the keyboard shortcut, the app presses <kbd>Esc</kbd> in the game before opening and again after closing. With a controller combo that includes <kbd>Select</kbd> or <kbd>Start</kbd>, the button itself already pauses, so no Esc is sent. Turn it off with **Pause the game when opening the panel** in the tray, or change the key with `pause_key`.

<p align="center">
  <img src="docs/media/panel.png" width="340" alt="The in-game panel listing a game's achievements by tier">
</p>

---

## 🏅 Trophy Room

Your whole library, outside the game, to decide what to hunt next. Open it from the tray.

<p align="center">
  <img src="docs/media/trophy-room.png" alt="Trophy Room overview: hunter level, trophy counts, the game to keep playing, Platinums within reach, recent and rarest achievements" width="100%">
</p>

| Section | What you get |
|---|---|
| **Overview** | Hunter level, trophy count, the game to keep playing and its most common missing achievements, Platinums within reach (how many are left and the hardest one), recent unlocks and your rarest achievements. Click a trophy count to see those trophies separated by game |
| **Recent** | Unlocked achievements of every game, newest first |
| **What to unlock next** | The next easy achievement in each game, or the easiest ones across your library |
| **All missing achievements** | Every locked achievement, filtered by global % range |
| **Games** | Cover grid; open a game to see all its trophies |
| **Friends** | Who is playing now and for how long, and what friends played in the last 2 weeks with their achievements, next to yours |
| **Compare** | Your totals, rarest achievements and each game in common next to a friend's or any public profile's |

Countable achievements show their progress (`37/100`) for games whose Steam files are on this computer, and `?/target` when only the description gives the number.

Hidden achievements keep their description concealed: click one to reveal it, or use **Reveal hidden** to show them all. That choice is remembered.

Without a key, the Trophy Room uses the Steam data available on this computer. To retrieve your library, profile and achievement progress through the **Steam Web API**, including games not present locally, add a free key and make your Steam game details public:

1. Open [steamcommunity.com/dev/apikey](https://steamcommunity.com/dev/apikey). Steam requires the account to have spent at least US$5.
2. Set *Domain Name* to `localhost` and generate the key.
3. Paste it into the Trophy Room.

<details>
<summary>Where the key goes, syncing, and controller navigation</summary>

The key is stored locally and only sent to the Steam Web API. Test, change or remove it with **Steam key…** in the tray. Without a key, the room can use locally available game data and previously cached information; public achievement percentages and icons may still be downloaded from Steam.

Syncing runs in the background at no more than 4 requests per second. The Trophy Room opens instantly with saved data, refreshes on its own when the last sync is older than 6 hours, and has a **Refresh** button. Achievements earned on other devices, like a Steam Deck, show up too. If your profile's game details are private, the Trophy Room tells you how to make them public.

**Friends** and **Compare** need the key and depend on each profile's privacy. They read Steam only while the page is open and save none of the other players' data. Steam doesn't say when a game was opened, so the time counts from when the app first saw it running.

The bar at the bottom shows the commands of each page, for keyboard or controller, and can also be clicked (handy on a remote screen). Arrows or D-pad move, <kbd>Enter</kbd> or <kbd>▼</kbd> opens, <kbd>Esc</kbd> or <kbd>▶</kbd> goes back to the menu, and <kbd>Ctrl</kbd> + <kbd>Tab</kbd> or <kbd>LB</kbd> / <kbd>RB</kbd> switch page. One click opens an item.

</details>

---

## 🐉 Known boss fights (Limitations)

**Both systems**

- **Missing a notification?** Check `guide2achieve.log` in the app's cache folder (`~/.cache/Guide2Achieve` on Linux, `%LOCALAPPDATA%\cache\Guide2Achieve` on Windows): it records each achievement detected, built and shown, plus any errors. It stays on your computer.
- **Double notifications?** Turn off Steam's own achievement notification in its notification settings.

**Linux**

- **Wayland** isn't supported yet; use an X11 session.

<details>
<summary>Black screen when launching from Big Picture</summary>

Big Picture enables Proton's **Xalia** (controller navigation), which can turn some Electron games black. Add `PROTON_USE_XALIA=0 %command%` to the game's launch options.

</details>

**Windows**

- Support is **experimental**; it has been tested with one game so far.
- The **tray icon starts hidden** behind the **^** arrow next to the clock.
- Games that read the keyboard through **Raw Input** may ignore the auto-pause Esc.

**Tested on**

- **Linux:** Linux Mint 22.3 (Cinnamon 6.6.9, X11) with Cookie Clicker under Proton 11.0: the trophy shows over the fullscreen game in real time.
- **Windows:** Windows 11 with The Witcher 3: notifications work.

Tested it somewhere else? [Tell us](https://github.com/Taresu/Guide2Achieve/issues).

---

## ❓ Hidden achievements (FAQ)

Click to reveal.

<details>
<summary><strong>Does Guide2Achieve inject code into games?</strong></summary>

**No.** Guide2Achieve reads the achievement files Steam saves; it does not inject code into games or modify the Steam folder. Compatibility with individual anti-cheat systems has not yet been verified.

</details>

<details>
<summary><strong>Does my data leave my computer?</strong></summary>

**Yes.** Notifications use Steam's local files. Steam and its content providers supply public percentages and images; with your optional key, the app also requests your profile, games and progress from the Steam Web API. Supported installations check GitHub for updates. Guide links open searches only when you click them. These services receive connection details; game and achievement names may be included in guide searches. Local cache can contain your account and progress. See the [privacy notice](PRIVACY.md) for storage, recipients and deletion instructions.

</details>

<details>
<summary><strong>Can I use it in Portuguese?</strong></summary>

**Yes.** Use tray icon → **Language / Idioma** → Português (Brasil). Want another language? See [Translations](CONTRIBUTING.md#translations).

</details>

<details>
<summary><strong>Is this a stable release?</strong></summary>

**No.** Version 0.x is a pre-release: features and settings may change. From 1.0.0 on, the project will follow [SemVer](https://semver.org/) for its commands and settings. Python modules are not a public API.

</details>

---

## 🤝 Contributing

Bug reports, testing on other distros, translations and code are all welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md); report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).

<details>
<summary>Development</summary>

```bash
uv sync
QT_QPA_PLATFORM=offscreen uv run pytest
uv run python tools/make_trophies.py FOLDER  # make the trophy icons from large drawings
uv run python tools/make_sounds.py        # regenerate the sounds
uv run python tools/make_readme_media.py  # regenerate the README images (needs ffmpeg)
```

On Windows (PowerShell), run the tests with `$env:QT_QPA_PLATFORM = "offscreen"; uv run pytest`.

The README images are rendered by the app's own drawing code with a fictional library; no real game or account appears in them.

</details>

---

## 🧪 Testers

Thank you to everyone who tests Guide2Achieve and helps make it better! Testers can be credited here by their GitHub username or by their preferred name, with their permission.

- [@LucasSgarbi](https://github.com/LucasSgarbi): first test on Windows 11, with The Witcher 3.

---

## 📄 License

Copyright © 2026 Thales Salata. Guide2Achieve is free software under the [GNU General Public License, version 3 only](LICENSE) (`GPL-3.0-only`): you can use, change and share it, and versions you distribute must stay open under the same license. It comes with no warranty.

The name "Guide2Achieve" and its logo are not covered by that license: see [TRADEMARK.md](TRADEMARK.md). Versions up to 0.4.1 were released under MIT and stay that way.

Code, trophy icons and sounds are original, with the [credits](src/guide2achieve/assets/sounds/CREDITS.md) of the instruments. Dependencies have their own licenses. Guide2Achieve is an independent project, not affiliated with Valve or Sony.

<p align="center"><br><img src="docs/media/readme-trophy.png" width="380" alt="You earned a trophy: Lore Keeper. Read the whole README. Gold, ultra rare, 0.4%"></p>
