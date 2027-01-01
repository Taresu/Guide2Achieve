"""Update checks and self-update through uv.

Two channels:

- ``stable``: GitHub releases (pre-releases included while the project has no final release),
  compared by version with the installed package.
- ``testing``: the latest commit of a branch (e.g. ``main``), compared by commit SHA.

Updating runs ``uv tool install --reinstall "guide2achieve @ <zip pinned to a tag or commit>"``
and restarts the app from the installed tool. The installed source is read from the package's
``direct_url.json`` (written by uv/pip): a branch zip URL also tells which branch to follow.
Editable/development installs never update themselves.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from guide2achieve.services.http import HttpGet, http_get

REPO = "Taresu/Guide2Achieve"
API = f"https://api.github.com/repos/{REPO}"
ARCHIVE = f"https://github.com/{REPO}/archive"
PACKAGE = "guide2achieve"
STABLE, TESTING = "stable", "testing"
OVERRIDES = Path(__file__).parents[1] / "assets" / "uv-overrides.txt"  # no C compiler needed

_SHA = re.compile(r"/archive/([0-9a-f]{40})\.zip$")
_TAG = re.compile(r"/archive/refs/tags/([^/]+)\.zip$")
_BRANCH = re.compile(r"/archive/refs/heads/(.+)\.zip$")


@dataclass(frozen=True)
class Installed:
    """Where the running copy came from."""

    version: str
    editable: bool = False
    sha: str = ""      # commit, when installed from a commit-pinned zip
    tag: str = ""      # release tag, when installed from a tag zip
    branch: str = ""   # branch, when installed from a branch zip (commit unknown)

    @property
    def can_update(self) -> bool:
        return not self.editable


@dataclass(frozen=True)
class Update:
    channel: str
    label: str  # what the menu shows: a tag (v0.3.0) or a short commit (abc1234)
    ref: str    # tag or full commit SHA
    url: str    # zip pinned to that tag or commit


def parse_direct_url(raw: str | None, version: str) -> Installed:
    try:
        info = json.loads(raw) if raw else {}
    except ValueError:
        info = {}
    if (info.get("dir_info") or {}).get("editable") or "dir_info" in info:
        return Installed(version, editable=True)
    url = str(info.get("url", ""))
    for pattern, field in ((_SHA, "sha"), (_TAG, "tag"), (_BRANCH, "branch")):
        m = pattern.search(url)
        if m:
            return Installed(version, **{field: m.group(1)})
    return Installed(version)


def installed() -> Installed:
    if getattr(sys, "frozen", False):
        return Installed("0", editable=True)  # portable builds are updated manually
    from importlib import metadata

    try:
        dist = metadata.distribution(PACKAGE)
    except metadata.PackageNotFoundError:
        return Installed("0", editable=True)  # running from a source tree
    return parse_direct_url(dist.read_text("direct_url.json"), dist.version)


def version_key(text: str) -> tuple[int, ...]:
    match = re.fullmatch(r"[vV]?(\d+)\.(\d+)\.(\d+)(?:-?(a|alpha|b|beta|rc)\.?([0-9]+))?(?:\+.*)?",
                         text, re.IGNORECASE)
    if not match:
        return (0, 0, 0, -1, 0)
    major, minor, patch, stage, serial = match.groups()
    order = {"a": 0, "alpha": 0, "b": 1, "beta": 1, "rc": 2}
    return (int(major), int(minor), int(patch), order[stage.lower()] if stage else 3, int(serial or 0))


def _get_json(get: HttpGet, url: str):
    return json.loads(get(url).decode("utf-8"))


def check_stable(current_version: str, get: HttpGet = http_get) -> Update | None:
    releases = _get_json(get, f"{API}/releases?per_page=20")
    tags = [r["tag_name"] for r in releases if isinstance(r, dict) and not r.get("draft") and r.get("tag_name")]
    if not tags:
        return None
    newest = max(tags, key=version_key)
    if version_key(newest) <= version_key(current_version):
        return None
    return Update(STABLE, newest, newest, f"{ARCHIVE}/refs/tags/{newest}.zip")


def branch_head(branch: str, get: HttpGet = http_get) -> str:
    sha = str(_get_json(get, f"{API}/commits/{branch}").get("sha", ""))
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError("unexpected answer from GitHub")
    return sha


def check_testing(branch: str, current_sha: str, get: HttpGet = http_get) -> tuple[str, Update | None]:
    """Returns (branch head, update). An unknown `current_sha` is not an update: the caller records the head."""
    head = branch_head(branch, get)
    if not current_sha or head == current_sha:
        return head, None
    return head, Update(TESTING, head[:7], head, f"{ARCHIVE}/{head}.zip")


# ---- installing ----
def find_uv(env: dict | None = None) -> str | None:
    env = os.environ if env is None else env
    exe = "uv.exe" if sys.platform == "win32" else "uv"
    # not shutil.which: on Windows it looks in the current folder first, which may hold any file
    for folder in env.get("PATH", "").split(os.pathsep):
        found = Path(folder.strip('"')) / exe
        if found.is_absolute() and found.is_file() and os.access(found, os.X_OK):
            return str(found)
    home = Path(env.get("USERPROFILE") or env.get("HOME") or Path.home())
    for folder in (home / ".local" / "bin", home / ".cargo" / "bin"):
        if (folder / exe).is_file():
            return str(folder / exe)
    return None


def install_args(uv: str, update: Update) -> list[str]:
    return [uv, "tool", "install", "--reinstall", "--overrides", str(OVERRIDES), f"{PACKAGE} @ {update.url}"]


# Runs with the base interpreter, outside the app's environment: on Windows the files of a running
# environment are locked, so the app quits first and this script reinstalls and starts it again.
# Python adds the current folder to the import path with -c and -m: -I and -P turn that off, so a
# file there (the app may have been opened from any folder) never runs as if it were a module.
HELPER = r"""
import json, os, subprocess, sys, time
a = json.loads(sys.argv[1])
win = sys.platform == "win32"

def alive(pid):
    if win:
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
        if not h:
            return False
        r = k.WaitForSingleObject(h, 0)
        k.CloseHandle(h)
        return r == 0x102  # WAIT_TIMEOUT: still running
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False

end = time.time() + 60
while alive(a["pid"]) and time.time() < end:
    time.sleep(0.25)
flags = 0x08000000 if win else 0  # CREATE_NO_WINDOW
err = ""
try:
    r = subprocess.run(a["install"], capture_output=True, text=True, creationflags=flags, timeout=900)
    if r.returncode != 0:
        msg = (r.stderr or r.stdout or "").strip()
        err = msg.splitlines()[-1] if msg else "uv failed"
except Exception as e:
    err = str(e) or type(e).__name__
python = a["fallback"]
if not err:
    try:
        d = subprocess.run([a["uv"], "tool", "dir"], capture_output=True, text=True, creationflags=flags,
                           timeout=60).stdout.strip()
        cand = (os.path.join(d, a["package"], "Scripts", "pythonw.exe") if win
                else os.path.join(d, a["package"], "bin", "python"))
        if os.path.exists(cand):
            python = cand
        else:
            err = "installed tool not found"
    except Exception as e:
        err = str(e) or type(e).__name__
if err:
    os.makedirs(os.path.dirname(a["error_file"]), exist_ok=True)
    with open(a["error_file"], "w", encoding="utf-8") as f:
        f.write(err)
env = dict(os.environ)
env[a["restart_env"]] = "1"
kw = {"creationflags": 0x00000008 | 0x00000200} if win else {"start_new_session": True}
subprocess.Popen([python, "-P", "-m", a["package"]], env=env, stdin=subprocess.DEVNULL,
                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)
"""


def helper_python(platform: str = sys.platform) -> str:
    base = Path(getattr(sys, "_base_executable", "") or sys.executable)
    if platform == "win32" and base.name.lower() == "python.exe" and base.with_name("pythonw.exe").is_file():
        return str(base.with_name("pythonw.exe"))
    return str(base)


def start_update(update: Update, error_file: Path, popen: Callable = subprocess.Popen,
                 platform: str = sys.platform) -> str:
    """Starts the helper that reinstalls once this process exits. Returns "" or an error message.

    The caller must quit the app right after a successful call.
    """
    from guide2achieve.app.restart import RESTART_ENV

    uv = find_uv()
    if uv is None:
        return "uv not found"
    if platform == "win32":
        from guide2achieve.app.autostart import gui_python

        fallback = gui_python()
        kw = {"creationflags": 0x00000008 | 0x00000200}  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    else:
        fallback = sys.executable
        kw = {"start_new_session": True}
    payload = json.dumps({"pid": os.getpid(), "uv": uv, "install": install_args(uv, update),
                          "package": PACKAGE, "fallback": fallback, "error_file": str(error_file),
                          "restart_env": RESTART_ENV})
    try:
        popen([helper_python(platform), "-I", "-c", HELPER, payload], cwd=Path.home(), stdin=subprocess.DEVNULL,
              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)
    except OSError as e:
        return str(e)
    return ""
