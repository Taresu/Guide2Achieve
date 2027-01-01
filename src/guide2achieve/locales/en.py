"""User-facing text in English (default language)."""

TIER_LABELS = {"BRONZE": "Bronze", "SILVER": "Silver", "GOLD": "Gold", "PLATINUM": "Platinum"}
BAND_LABELS = {"LEGENDARY": "Legendary", "ULTRA_RARE": "Ultra rare", "VERY_RARE": "Very rare",
               "RARE": "Rare", "UNCOMMON": "Uncommon", "COMMON": "Common", "VERY_COMMON": "Very common",
               "NEAR_UNIVERSAL": "Almost universal"}
RARITY_ALL = "All rarities"
RARITY_UNKNOWN = "Unknown rarity"
RARITY_EXPLANATION = "Rarity is based on Steam's global percentage of players who unlocked the achievement."

PLATINUM_TITLE = "PLATINUM"
PLATINUM_COUNT = "{n}/{n} achievements"
PLATINUM_RARITY = "You're among the {pct} who completed it"
SUMMARY_TITLE = "+{n} trophies"
PLATINUM_CLOSE_HINT = "Hold B / ○ or Esc to close"
PLATINUM_WON = "Earned on {date}"
PLATINUM_REPLAY = "Replay the Platinum"
JOURNEY_PLAYED = "played"
JOURNEY_DAYS = ("day of journey", "days of journey")
JOURNEY_OPENED = ("time opened", "times opened")
JOURNEY_RAREST = "Your rarest achievements"
JOURNEY_FIRST = "First: {name} · {date}"
JOURNEY_LAST = "Last: {name} · {date}"
DETAIL_SEP = " · "

APP_NAME = "Guide2Achieve"
MENU_NOTIFICATIONS = "Notifications enabled"
MENU_SOUND = "Sound"
MENU_VIBRATION = "Vibrate the controller"
MENU_CLICK_DETAILS = "Click a notification to see its details"
MENU_PLATINUM_SURPRISE = "Show the Platinum when opening a finished game"
MENU_TEST = "Test trophies"
MENU_AUTOSTART = "Start with the system"
MENU_QUIT = "Quit"
TRAY_TOOLTIP = "Guide2Achieve — tracking your achievements"

STEAM_NOT_FOUND_TITLE = "Steam not found"
STEAM_NOT_FOUND = (
    "Couldn't find a Steam installation or a logged-in user on this computer.\n"
    "Open Steam, log in once and try again."
)

FIRST_RUN_TITLE = "Welcome to Guide2Achieve"
FIRST_RUN = (
    "Guide2Achieve shows your trophies on top of the game, in fullscreen or windowed mode.\n\n"
    "To avoid seeing two notifications per achievement, you can turn off Steam's achievement "
    "notification in its notification settings.\n\n"
    "The app lives in the system tray icon."
)
FIRST_RUN_TRAY_WINDOWS = ("On Windows, the icon may be hidden behind the ^ arrow next to the clock. "
                          "Drag it onto the taskbar to keep it always visible.")
TRAY_RUNNING = "Guide2Achieve is running. The trophy icon is in the system tray, next to the clock; if you don't see it, click the ^ arrow."

DEMO_TROPHY_TITLE = "First trophy"
DEMO_PLATINUM_GAME = "Guide2Achieve"
DEMO_PLATINUM_DETAIL = "42/42 achievements · You're among the 4.1% who completed it"

ALREADY_RUNNING = "Guide2Achieve is already running. Look for the trophy icon in the system tray."

FILTER_LABELS = {"ALL": "All", "PENDING": "Locked", "UNLOCKED": "Unlocked", "HIDDEN": "Hidden"}
SORT_LABELS = {"DEFAULT": "Default", "RARITY": "Rarity", "DATE": "Date", "NAME": "Name"}
UNLOCKED_ON = "Unlocked on {date}"
UNLOCKED_NO_DATE = "Unlocked"
RECENT_TITLE = "Recently unlocked"
NEW_BADGE = "NEW"
AGO_NOW = "Just now"
AGO_MINUTES = "{n} min ago"
AGO_HOURS = "{n} h ago"
AGO_DAYS = "{n} d ago"

PANEL_LAST_GAME = "Last game: {game}"
PANEL_PROGRESS = "{unlocked}/{total} · {pct}%"
PANEL_SORT = "Sort: {label}"
PANEL_SEARCH = "Search achievements…"
PANEL_SECRET = "Confirm to reveal for 5 seconds"
SECRET_NAME = "Secret achievement"
PANEL_FOOTER = "▼ Confirm   ▶ Back   ◀ Sort   ▲ Reveal hidden   LB/RB Filters"
PANEL_NO_GAME = "No game with achievements found yet."

MENU_OPEN_PANEL = "Open panel"
MENU_RECORD_COMBO = "Record controller shortcut…"
COMBO_TITLE = "Controller shortcut"
COMBO_PROMPT = "Hold the button combination that will open the panel (2 to 4 buttons), then release."
COMBO_DONE = "Shortcut recorded"
COMBO_TIMEOUT = "No combination detected"


SORT_ASC = "Ascending"
SORT_DESC = "Descending"
PANEL_FOOTER_2 = "Start Reverse order   ·   F2 reverses on the keyboard"

MENU_PAUSE_GAME = "Pause the game when opening the panel"

MENU_RESTART = "Restart"

BAR_TOOLTIP = "{tier}: {got} of {total} ({pct}%)"

GUIDE_STEAM = "Steam guides"
GUIDE_YOUTUBE = "YouTube video"
GUIDE_WEB = "Search the web"
CARD_CLOSE = "Close"
CARD_HINT = "D-pad / arrows: choose  ·  bottom button / Enter: open  ·  right button / Esc: close"
CARD_HOW = "How to get it"

OPEN_SALA = "🏆 Trophy Room"

SALA_TITLE = "Trophy Room"
MISSING_TABS = {"pending": "Locked", "all": "All", "unlocked": "Unlocked"}
MISSING_SORTS = {"percent": "Global %", "name": "Name", "game": "Game", "date": "Date"}
MISSING_MODES = {"list": "List", "compact": "Compact"}
MISSING_COUNT = "{n} achievements"

OV_LEVEL = "Level {level}"
OV_LEVEL_NEXT = "{pct}% to level {next}"
NEXT_HIDE_TIP = "Hide this game from the list"
OV_CONTINUE = "Keep playing"
OV_REACH = "Platinums within reach"
OV_RECENT = "Recently unlocked"
OV_NEXT_UP = "Most common ones you still need"
OV_MISSING_ONE = "1 to go"
OV_MISSING = "{n} to go"
OV_HARDEST = "Hardest: {pct}"
OV_PLAYED = "Played on {date}"
OV_SUMMARY = "Unlocked in the last 30 days: {recent} · Games in progress: {games}"
OV_RAREST = "Your rarest achievements"
OV_SEE_ALL = "See all"
OV_TIER_TIP = "See your {tier} trophies"
TROPHIES_TITLE = "{tier} · {n} trophies · {games} games"
TROPHIES_EMPTY = "No trophies here yet."
TROPHIES_ORDERS = {"count": "Most trophies", "name": "Game", "date": "Newest"}
CARD_MINUS = "−1"
CARD_PLUS = "+1"
CARD_COUNT = "Your count"
CARD_TARGET = "Target"
PROGRESS_MANUAL_MARK = "✎"
PROGRESS_MANUAL_HINT = "counted by you"
PROGRESS_UNKNOWN_HELP_NOCOUNT = (
    "Steam and the game don't share this progress while you play. The target comes from the description."
)
PROGRESS_UNKNOWN_HELP = (
    "Steam and the game don't share this progress while you play. "
    "The target comes from the description; keep your own count with −1 / +1."
)
NEXT_BY_GAME = "By game"
NEXT_OVERALL = "Easiest overall"
SALA_SECRET = "Click to reveal until the app closes"
SALA_SECRET_UNKNOWN = "Steam doesn't publish this hidden achievement's description."
SALA_REVEAL_SECRETS = "Reveal hidden"
SALA_HIDE_SECRETS = "Hide hidden"
NEXT_STARTED_ONLY = "Only games I've started"
NEXT_EMPTY = "Nothing here yet — play a bit and come back!"
GAMES_SORTS = {"percent": "% complete", "name": "Name", "playtime": "Playtime", "last": "Last played"}
GAMES_FILTERS = {"all": "All", "with": "With achievements", "complete": "Complete", "in_progress": "In progress", "not_started": "Not started"}

SALA_SECTIONS = ["Overview", "Recent", "What to unlock next", "All missing achievements", "My games", "Friends", "Compare"]
SALA_SYNCING = "Syncing {done}/{total} games…"
SALA_SYNC_DONE = "Library updated"
SALA_REFRESH = "Refresh"
KEY_TITLE = "Connect your Steam library"
KEY_STEPS = (
    "<div>"
    "<p style='margin:0 0 12px 0; line-height:140%'><b>1.</b> Open <a href=\"https://steamcommunity.com/dev/apikey\" style=\"color:#9fb4ff\">"
    "steamcommunity.com/dev/apikey</a>. The account must have spent at least US$5 on Steam.</p>"
    "<p style='margin:0 0 12px 0; line-height:140%'><b>2.</b> In <b>Domain Name</b>, type <b>localhost</b> and generate the key.</p>"
    "<p style='margin:0; line-height:140%'><b>3.</b> Paste the key below. It stays on this computer and is sent to the Steam Web API to read your profile, games and achievements.</p>"
    "<p>Steam's API terms restrict sharing keys. Whether using a personal key in this app is permitted has not been confirmed with Valve.</p>"
    "<p><a href=\"https://github.com/Taresu/Guide2Achieve/blob/main/PRIVACY.md\" style=\"color:#9fb4ff\">Privacy notice</a></p>"
    "</div>"
)
KEY_PLACEHOLDER = "Paste your Steam Web API key here"
KEY_VALIDATE = "Validate"
KEY_SKIP = "Not now"
KEY_REMOVE = "Remove key"
KEY_CHECKING = "Validating…"
KEY_INVALID = "Invalid key. Make sure you copied the whole key."
PROFILE_PRIVATE = ("Your profile's game details are private. On Steam: Profile → Edit Profile → Privacy → "
                   "\"Game details\" = Public. Meanwhile, we're showing the games on this computer.")
KEY_NETWORK = "Couldn't reach Steam right now. Try again in a moment."
KEY_MISSING_BANNER = "Using local and cached data. Add a Steam Web API key to retrieve your library and achievements."
MENU_SALA = "Trophy Room"
MENU_KEY = "Steam key…"
MENU_PRIVACY = "Privacy notice…"
MENU_CLEAR_DATA = "Remove local data…"
PRIVACY_NOTICE_TITLE = "Privacy and data"
PRIVACY_FIRST_RUN = ("Guide2Achieve reads Steam data on this computer and stores local game and achievement data. "
                     "It contacts Steam for public data and GitHub for updates when enabled. "
                     "A Steam Web API key is optional. See Privacy notice in the tray menu for details and deletion.")
PRIVACY_CLEAR_TITLE = "Remove local data"
PRIVACY_CLEAR_CONFIRM = ("Quit now and remove the saved Steam API key, your manual achievement counts and all Guide2Achieve cached data "
                         "for all accounts the next time the app starts? Settings remain. "
                         "This does not revoke the Steam key or delete Steam files or third-party data.")
PRIVACY_CLEAR_FAILED = "Could not remove or schedule removal of local data. Check file permissions and try again."
PRIVACY_CLEAR_DONE = "The saved key and local cached data were removed. Steam data may be read again when the app starts."

KEY_SAVED_TITLE = "Steam key"
KEY_SAVED_STATUS = "A key is saved on this computer. Test the connection, or choose to change or remove the key."
KEY_TEST = "Test key"
KEY_CHANGE = "Change key"
KEY_BACK = "Back"

NEXT_GAME_LINE = "{pct}% · {left} left  —  next: {name}"

MENU_LANGUAGE = "Language / Idioma"

DECIMAL_SEP = "."
THOUSANDS_SEP = ","
SCALES = (("million", "million"), ("billion", "billion"), ("trillion", "trillion"))
LARGE_SCALES = tuple((w, w) for w in (
    'quadrillion',
    'quintillion',
    'sextillion',
    'septillion',
    'octillion',
    'nonillion',
    'decillion',
    'undecillion',
    'duodecillion',
    'tredecillion',
    'quattuordecillion',
    'quindecillion',
    'sexdecillion',
    'septendecillion',
    'octodecillion',
    'novemdecillion',
    'vigintillion',
    'unvigintillion',
    'duovigintillion',
    'trevigintillion',
    'quattuorvigintillion',
    'quinvigintillion',
    'sexvigintillion',
    'septenvigintillion',
    'octovigintillion',
    'novemvigintillion',
    'trigintillion',
    'untrigintillion',
    'duotrigintillion',
    'tretrigintillion',
    'quattuortrigintillion',
    'quintrigintillion',
    'sextrigintillion',
    'septentrigintillion',
    'octotrigintillion',
    'novemtrigintillion',
    'quadragintillion',
    'unquadragintillion',
    'duoquadragintillion',
    'trequadragintillion',
    'quattuorquadragintillion',
    'quinquadragintillion',
    'sexquadragintillion',
    'septenquadragintillion',
    'octoquadragintillion',
    'novemquadragintillion',
    'quinquagintillion',
    'unquinquagintillion',
    'duoquinquagintillion',
    'trequinquagintillion',
    'quattuorquinquagintillion',
    'quinquinquagintillion',
    'sexquinquagintillion',
    'septenquinquagintillion',
    'octoquinquagintillion',
    'novemquinquagintillion',
    'sexagintillion',
    'unsexagintillion',
    'duosexagintillion',
    'tresexagintillion',
    'quattuorsexagintillion',
    'quinsexagintillion',
    'sexsexagintillion',
    'septensexagintillion',
    'octosexagintillion',
    'novemsexagintillion',
    'septuagintillion',
    'unseptuagintillion',
    'duoseptuagintillion',
    'treseptuagintillion',
    'quattuorseptuagintillion',
    'quinseptuagintillion',
    'sexseptuagintillion',
    'septenseptuagintillion',
    'octoseptuagintillion',
    'novemseptuagintillion',
    'octogintillion',
    'unoctogintillion',
    'duooctogintillion',
    'treoctogintillion',
    'quattuoroctogintillion',
    'quinoctogintillion',
    'sexoctogintillion',
    'septenoctogintillion',
    'octooctogintillion',
    'novemoctogintillion',
    'nonagintillion',
    'unnonagintillion',
    'duononagintillion',
    'trenonagintillion',
    'quattuornonagintillion',
    'quinnonagintillion',
    'sexnonagintillion',
    'septennonagintillion',
    'octononagintillion',
    'novemnonagintillion',
    'centillion',
))
DATE_FORMAT = "%Y-%m-%d"

MENU_UPDATES = "Updates"
MENU_UPDATE_STABLE = "Releases"
MENU_UPDATE_TESTING = "Test builds ({branch})"
MENU_UPDATE_CHECK = "Check now"
MENU_UPDATE_APPLY = "Update to {label} and restart"
UPDATE_AVAILABLE_TITLE = "Update available"
UPDATE_AVAILABLE = "Guide2Achieve {label} is available. Open the tray menu to update."
UPDATE_NONE = "You're on the latest version."
UPDATE_INSTALLING = "Updating… Guide2Achieve restarts when it's done."
UPDATE_FAILED = "Couldn't update: {error}"
UPDATE_DEV = "Development install: runs the code in the project folder. Use Restart after changing it."
VERSION_DEV = "development"
VERSION_TEST = "test build {build}"
VERSION_PORTABLE = "portable"
UPDATE_PORTABLE = "Portable build: download a newer build to update."

# Trophy Room command bar
NAV_OPEN = "Open game"
NAV_MENU = "Menu"
NAV_BACK = "Back"
NAV_PAGES = "Switch page"
NAV_CHOOSE_PAGE = "Choose page"
NAV_ENTER = "Enter page"
NAV_MOVE = "Move"
NAV_SORT = "Sort"
NAV_REVERSE = "Reverse"
NAV_FILTER = "Filter"
NAV_COMPACT = "List / compact"
NAV_MODE = "By game / overall"
NAV_HIDE = "Hide game"
NAV_STARTED = "Started games only"
NAV_REVEAL = "Reveal hidden"
NAV_DETAILS = "Details"
NAV_FOLD_ONE = "Open / close"
NAV_TROPHY = "Switch trophy"
NAV_FOLD = "Open / close all"

# achievement table
COL_ACHIEVEMENT = "Achievement"
COL_GAME = "Game"
COL_RARITY = "Rarity"
COL_PERCENT = "Global %"
COL_PROGRESS = "Progress"
COL_UNLOCKED = "Unlocked"
COL_PROGRESS_OR_DATE = "Progress / date"

# Friends page
FR_PLAYING = "Playing now"
FR_ONLINE = "Online"
FR_POPULAR = "Most played by friends in the last 2 weeks"
FR_OFFLINE = "Offline"
FR_FOR = "for {time}"
FR_AT_LEAST = "for at least {time}"
FR_JUST_NOW = "seen just now"
FR_YOU = "You: {count}"
FR_NOT_IN_LIBRARY = "Not in your library"
FR_LAST_SEEN = "Last online {when}"
FR_LAST_SEEN_UNKNOWN = "Offline"
FR_ONE_FRIEND = "1 friend · {hours}"
FR_N_FRIENDS = "{n} friends · {hours}"
FR_MORE_GAMES = "+{n} games"
FR_ONE_MORE_GAME = "+1 game"
FR_NO_RECENT = "Nothing played in the last 2 weeks"
FR_PRIVATE = "Game details not visible to you"
FR_LOADING_GAMES = "Loading games…"
FR_SUMMARY = "{total} friends · {online} online · {playing} playing"
FR_LOADING = "Loading your friends…"
FR_LOADING_DETAILS = "loading games and achievements…"
FR_NOTE = "Read from Steam only while this page is open. Friends' data is not saved."
FR_NO_KEY = "To see your friends, add your Steam key in the tray menu: Steam key…"
FR_LIST_PRIVATE = ("Your friends list is private. On Steam: Profile → Edit Profile → Privacy Settings → Friends List, "
                   "choose Public.")
FR_KEY_INVALID = "Steam refused the saved key. Check it in the tray menu: Steam key…"
FR_NETWORK = "Couldn't reach Steam now. Trying again in a minute."
FR_NONE = "Your friends list is empty."
NAV_PROFILE = "Open Steam profile"
NAV_STORE = "See in the store"

# Compare page
CMP_PLACEHOLDER = "Steam profile link, SteamID or custom name…"
CMP_BUTTON = "Compare"
CMP_INTRO = "Compare your achievements with anyone whose Steam game details are public."
CMP_PICK = "Choose a friend"
CMP_PICK_NOTE = "Opens the Friends page: choose anyone there to compare"
CMP_NOTE = "Read from Steam only while this page is open. The other player's data is not saved."
CMP_LOADING = "Loading the profile…"
CMP_READING = "{name}: reading achievements, {done} of {total} games…"
CMP_READY = "You and {name} · {n} games in common"
CMP_READY_ONE = "You and {name} · 1 game in common"
CMP_BAD_INPUT = "That doesn't look like a Steam profile. Paste the profile link, for example steamcommunity.com/id/name."
CMP_NOT_FOUND = "Steam didn't find that profile."
CMP_SELF = "That's your own profile. Choose someone else."
CMP_PRIVATE = "This profile's game details are not visible to you, so there is nothing to compare."
CMP_NO_KEY = "To compare, add your Steam key in the tray menu: Steam key…"
CMP_YOU = "You"
CMP_LEVEL = "Level"
CMP_PLATINUM = "Platinums"
CMP_GOLD = "Gold"
CMP_SILVER = "Silver"
CMP_BRONZE = "Bronze"
CMP_TOTAL = "Unlocked"
CMP_RAREST_MINE = "Your rarest"
CMP_RAREST_THEIRS = "Rarest of {name}"
CMP_SCOPE_COMMON = "games in common"
CMP_SCOPE_ANY = "any game"
CMP_SHOW_ANY = "Show any game"
CMP_SHOW_COMMON = "Show games in common"
CMP_BOTH_HAVE = "Both have it"
CMP_ONLY_YOU = "Only you"
CMP_YOU_LACK = "You don't have it"
CMP_COMMON = "Games in common"
CMP_NOT_VISIBLE = "{name}: not visible"
CMP_COUNT = "{name}: {count}"
CMP_FILTERS = ["All", "Only {name}", "Only you", "Both", "Neither"]
CMP_GAME_EMPTY = "No achievement here."
NAV_COMPARE = "Compare"
NAV_COMPARE_GAME = "Compare this game"
NAV_CHOOSE_FRIEND = "Choose a friend"

# Spacewar (app 480)
SPACEWAR_NOTE = "Valve's test game: may be another game under this name"
NAV_SPACEWAR = "What is Spacewar?"

# About window
MENU_ABOUT = "About Guide2Achieve…"
ABOUT_TITLE = "About Guide2Achieve"
ABOUT_VERSION = "Version {version}"
ABOUT_CHECK = "Check for updates"
ABOUT_CHECKING = "Checking for updates…"
ABOUT_AVAILABLE = "{label} is available."
ABOUT_NEWS = "What's new"
ABOUT_SITE = "Project on GitHub"
ABOUT_ISSUE = "Report a problem"
ABOUT_PRIVACY = "Privacy"
ABOUT_CLOSE = "Close"
ABOUT_LEGAL = "Free and open source (GPL-3.0). Independent project, not affiliated with Valve or Sony."
NAV_ABOUT = "About"
