"""Renders the README media with the app's own drawing code and synthetic data.

Usage: uv run python tools/make_readme_media.py
Renders offscreen on a virtual 1600×1000 screen and writes PNG/GIF files to
docs/media/. Needs ffmpeg for the GIF.
"""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QLinearGradient, QPainter, QPainterPath, QPixmap, QRadialGradient
from PySide6.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from guide2achieve import strings  # noqa: E402
from guide2achieve.core.journey import Journey, Rare  # noqa: E402
from guide2achieve.core.presenter import TrophyNotification  # noqa: E402
from guide2achieve.core.reveal import edge_light  # noqa: E402
from guide2achieve.core.tiers import Tier  # noqa: E402
from guide2achieve.ui.edge_light import EdgeLight  # noqa: E402
from guide2achieve.ui.platinum import PlatinumScene  # noqa: E402
from guide2achieve.ui.toast import LIGHT, TrophyToast  # noqa: E402
from guide2achieve.ui.trophies import trophy_pixmap  # noqa: E402

OUT = ROOT / "docs" / "media"
W, H = 960, 540
FPS = 20
GIF_W = 800


def _font(px: int, weight: QFont.Weight = QFont.Normal) -> QFont:
    f = QFont()
    f.setPixelSize(px)
    f.setWeight(weight)
    return f


def game_scene(k: int = 1) -> QImage:
    """An original, generic dusk landscape standing in for a game, `k` times as large."""
    img = QImage(W * k, H * k, QImage.Format_ARGB32_Premultiplied)
    p = QPainter(img)
    p.scale(k, k)
    p.setRenderHint(QPainter.Antialiasing)
    sky = QLinearGradient(0, 0, 0, H)
    sky.setColorAt(0, QColor("#141a33"))
    sky.setColorAt(0.55, QColor("#3b3563"))
    sky.setColorAt(1, QColor("#e08b5c"))
    p.fillRect(img.rect(), sky)
    sun = QRadialGradient(QPointF(640, 330), 120)
    sun.setColorAt(0, QColor(255, 214, 150, 230))
    sun.setColorAt(0.35, QColor(255, 190, 120, 120))
    sun.setColorAt(1, QColor(255, 190, 120, 0))
    p.setPen(Qt.NoPen)
    p.setBrush(sun)
    p.drawEllipse(QPointF(640, 330), 120, 120)
    for i in range(90):  # stars, fixed pattern
        x, y = (i * 137) % W, (i * 71) % 220
        p.setBrush(QColor(255, 255, 255, 40 + (i * 29) % 120))
        p.drawEllipse(QPointF(x, y), 0.9, 0.9)
    layers = [("#2b2550", 300, 70, 0.006), ("#1f1b3d", 350, 55, 0.011), ("#131029", 410, 40, 0.017)]
    for color, base, amp, freq in layers:
        path = QPainterPath(QPointF(0, H))
        for x in range(0, W + 8, 8):
            y = base - amp * (0.6 * math.sin(x * freq) + 0.4 * math.sin(x * freq * 2.3 + 1.7))
            path.lineTo(x, y)
        path.lineTo(W, H)
        p.setBrush(QColor(color))
        p.drawPath(path)
    # minimal HUD: health and stamina bars
    for i, (color, frac) in enumerate((("#e05a5a", 0.72), ("#5ab8e0", 0.45))):
        r = QRectF(28, H - 52 + i * 16, 200, 8)
        p.setBrush(QColor(0, 0, 0, 120))
        p.drawRoundedRect(r, 4, 4)
        p.setBrush(QColor(color))
        p.drawRoundedRect(QRectF(r.x(), r.y(), r.width() * frac, r.height()), 4, 4)
    p.end()
    return img


NOW = int(time.time())
GAMES = [  # (appid, name, colors, achievements, unlocked)
    (1001, "Lanterns of Vael", ("#2a3f7a", "#e0a95c"), 48, 48),
    (1002, "Orbital Courier", ("#0f3b4a", "#58d1c9"), 30, 27),
    (1003, "Hollow Pines", ("#1d3324", "#a8c56b"), 24, 20),
    (1004, "Tidebreaker", ("#13294b", "#6fa8ff"), 40, 18),
    (1005, "Rust & Rook", ("#3a1f1a", "#d9774b"), 36, 11),
    (1006, "Glasswork Garden", ("#3b2350", "#e7a6d8"), 20, 3),
]
WORDS = ["Ember", "Tide", "Hollow", "Glass", "Iron", "Moss", "Star", "Ash", "Frost", "Echo", "Lantern", "Orbit"]
ROLES = ["Warden", "Runner", "Keeper", "Seeker", "Breaker", "Walker", "Smith", "Courier", "Dreamer", "Hunter"]
GLYPHS = ["circle", "triangle", "diamond", "star", "hex"]


def _unlock_time(appid: int, i: int) -> int:
    """Unlocks spread over the last three weeks, so "recent" looks alive whenever the images are made."""
    return NOW - 40 * 60 - (i * 7 + appid * 5) % 60 * 9 * 3600


def _pct(appid: int, i: int) -> float:
    """Deterministic, Steam-like spread of global percentages (many common, few rare)."""
    x = ((appid * 7919 + i * 104729) % 1000) / 1000
    return round(max(0.3, 95 * x ** 2.2), 1)


def _ach_name(appid: int, i: int) -> str:
    return f"{WORDS[(appid + i) % len(WORDS)]} {ROLES[(appid * 3 + i * 7) % len(ROLES)]}"


def achievement_icon(colors: tuple[str, str], glyph: str, gray: bool, size: int = 64) -> QImage:
    img = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    g = QLinearGradient(0, 0, size, size)
    a, b = (QColor(colors[0]), QColor(colors[1]))
    if gray:
        a, b = QColor(a.lightness() // 2, a.lightness() // 2, a.lightness() // 2), QColor(110, 110, 110)
    g.setColorAt(0, a)
    g.setColorAt(1, b)
    p.setPen(Qt.NoPen)
    p.setBrush(g)
    p.drawRoundedRect(QRectF(0, 0, size, size), 10, 10)
    p.setBrush(QColor(255, 255, 255, 120 if gray else 225))
    c, r = size / 2, size * 0.24
    path = QPainterPath()
    if glyph == "circle":
        path.addEllipse(QPointF(c, c), r, r)
    else:
        n = {"triangle": 3, "diamond": 4, "hex": 6, "star": 10}[glyph]
        for k in range(n):
            rad = r * (0.45 if glyph == "star" and k % 2 else 1.15 if glyph == "star" else 1.1)
            ang = -math.pi / 2 + 2 * math.pi * k / n
            pt = QPointF(c + rad * math.cos(ang), c + rad * math.sin(ang))
            path.moveTo(pt) if k == 0 else path.lineTo(pt)
        path.closeSubpath()
    p.drawPath(path)
    p.end()
    return img


def cover(name: str, colors: tuple[str, str]) -> QImage:
    img = QImage(460, 215, QImage.Format_RGB32)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    g = QLinearGradient(0, 0, 460, 215)
    g.setColorAt(0, QColor(colors[0]))
    g.setColorAt(1, QColor(colors[1]))
    p.fillRect(img.rect(), g)
    p.setPen(Qt.NoPen)
    for i in range(6):
        p.setBrush(QColor(255, 255, 255, 14 + i * 4))
        p.drawEllipse(QPointF(360 - i * 30, 60 + i * 22), 90 - i * 12, 90 - i * 12)
    p.setPen(QColor(255, 255, 255, 240))
    p.setFont(_font(34, QFont.Bold))
    p.drawText(QRectF(24, 120, 420, 80), Qt.AlignLeft | Qt.AlignBottom | Qt.TextWordWrap, name)
    p.end()
    return img


def build_library(cache: Path) -> dict[int, list[tuple[str, str, float, bool]]]:
    """Writes covers and icons into a cache dir; returns per-game (api, name, pct, unlocked)."""
    lib = {}
    for appid, name, colors, total, unlocked in GAMES:
        cover(name, colors).save(str(cache / "covers" / f"{appid}.jpg"))
        (cache / "icons" / str(appid)).mkdir(parents=True, exist_ok=True)
        rows = []
        order = sorted(range(total), key=lambda i: -_pct(appid, i))  # common ones get unlocked first
        got = set(order[:unlocked])
        for i in range(total):
            api = f"ACH_{i:02d}"
            glyph = GLYPHS[(appid + i) % len(GLYPHS)]
            achievement_icon(colors, glyph, False).save(str(cache / "icons" / str(appid) / f"{api}.png"))
            achievement_icon(colors, glyph, True).save(str(cache / "icons" / str(appid) / f"{api}_g.png"))
            rows.append((api, _ach_name(appid, i), _pct(appid, i), i in got))
        lib[appid] = rows
    return lib


def _gold(cache: Path, name: str, percent: float, game: str, icon: str) -> TrophyToast:
    toast = TrophyToast(TrophyNotification("trophy", name, "", f"Ultra rare · {percent}%", Tier.GOLD,
                                           cache / "icons" / game / icon, percent=percent))
    toast.accept_clicks()  # with its x, as the app shows it
    return toast


def notification_frames(cache: Path) -> tuple[list[QImage], QImage]:
    """The Gold reveal, then the Platinum with its story, at the app's own timeline; and a still of the open card."""
    scene = game_scene()
    toast = _gold(cache, "Ember Warden", 3.2, "1001", "ACH_07.png")
    light = EdgeLight(QRect(0, 0, W, H), LIGHT[Tier.GOLD])
    icons = cache / "icons" / "1001"
    plat = PlatinumScene(TrophyNotification(
        "platinum", strings.PLATINUM_TITLE, "Lanterns of Vael", strings.DETAIL_SEP.join((strings.PLATINUM_COUNT.format(n=48), strings.PLATINUM_RARITY.format(pct="1.9%"))), Tier.PLATINUM, None,
        journey=Journey(48, 2538, 64, 37, (Rare("Keeper of the Last Light", 1.9, icons / "ACH_03.png"),
                                           Rare("Ember Warden", 3.2, icons / "ACH_07.png"),
                                           Rare("No Lantern Left Behind", 6.4, icons / "ACH_05.png")),
                        ("First Spark", 1767268800), ("Keeper of the Last Light", 1772712000))), keyboard=False)
    plat.accept_clicks()

    def gold(t: float) -> QImage:
        toast.seek(t)
        light.set_strength(edge_light(Tier.GOLD, t))
        img = scene.copy()
        p = QPainter(img)
        if edge_light(Tier.GOLD, t) > 0:
            p.drawPixmap(W - light.width(), 0, light.grab())
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        w, h = toast.width() / toast.scale, toast.height() / toast.scale  # the scene is half a 1080p screen
        p.drawPixmap(QRectF(W - w, 0, w, h), toast.grab(), QRectF(toast.rect()))
        p.end()
        return img

    def platinum(t: float, opacity: float = 1.0) -> QImage:
        plat.seek(t)
        img = scene.copy()
        p = QPainter(img)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setOpacity(opacity)
        w = H * plat.width() / plat.height()  # the scene is taller than this small screen
        p.drawPixmap(QRectF((W - w) / 2, 0, w, H), plat.grab(), QRectF(plat.rect()))
        p.end()
        return img

    def span(a: float, b: float) -> list[float]:
        return [a + k / FPS for k in range(round((b - a) * FPS))]

    idle = [scene] * round(0.5 * FPS)
    # the card and the words stay still for seconds: the middle is skipped
    frames = idle + [gold(t) for t in span(0, 5) + span(12.4, 14.5)] + idle
    frames += [platinum(t) for t in span(0, 5) + span(6.8, 13)]
    frames += [platinum(13 + k / FPS, 1 - k / (0.5 * FPS)) for k in range(round(0.5 * FPS))] + idle
    return frames, gold(4.0)


def write_gif(frames: list[QImage], path: Path) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise SystemExit("ffmpeg is required to build the GIF")
    with tempfile.TemporaryDirectory() as tmp:
        for i, f in enumerate(frames):
            f.save(f"{tmp}/f{i:04d}.png")
        palette = f"{tmp}/palette.png"
        src = ["-framerate", str(FPS), "-i", f"{tmp}/f%04d.png"]
        subprocess.run([ffmpeg, "-loglevel", "error", "-y", *src,
                        "-vf", f"scale={GIF_W}:-1:flags=lanczos,palettegen=stats_mode=diff", palette], check=True)
        subprocess.run([ffmpeg, "-loglevel", "error", "-y", *src, "-i", palette, "-lavfi",
                        f"scale={GIF_W}:-1:flags=lanczos[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle",
                        "-loop", "0", str(path)], check=True)


def _wait(app: QApplication, cond, timeout_s: float = 10.0) -> None:
    deadline = time.monotonic() + timeout_s
    while not cond():
        if time.monotonic() > deadline:
            raise SystemExit("timed out rendering the Trophy Room")
        app.processEvents()
        time.sleep(0.01)


def _settle(app: QApplication, seconds: float = 0.6) -> None:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        app.processEvents()
        time.sleep(0.01)


def panel_shot(app: QApplication, cache: Path, lib) -> QImage:
    from guide2achieve.app.panel_data import PanelData
    from guide2achieve.core.panel_model import build_rows
    from guide2achieve.services.icons import IconCache
    from guide2achieve.steam.schema import AchievementDef
    from guide2achieve.ui.panel import PanelWindow

    appid = 1002
    defs, unlocks, pcts = [], {}, {}
    for i, (api, name, pct, got) in enumerate(lib[appid]):
        stat, bit = 1 + i // 32, i % 32
        defs.append(AchievementDef(api, stat, bit, {"english": name}, {"english": "Deliver a parcel across the belt"},
                                   i % 11 == 5, f"{api}.png", f"{api}_g.png"))
        pcts[api] = pct
        if got:
            unlocks[(stat, bit)] = _unlock_time(appid, i)
    panel = PanelWindow(IconCache(cache))
    panel.show_data(PanelData(appid, "Orbital Courier", build_rows(defs, unlocks, pcts, "english"), True))
    panel.show_passive()
    _settle(app, 1.0)
    shot = panel.grab().toImage()
    panel.close()
    return shot


class _Api:
    """Stands in for the Steam Web API with the synthetic library."""

    lib: dict = {}

    def __init__(self, key, steamid, lang="english"):
        pass

    def profile(self):
        from guide2achieve.services.steam_api import Profile

        return Profile(76561197960265733, "Ash", "")

    def owned_games(self):
        from guide2achieve.services.steam_api import OwnedGame

        return [OwnedGame(a, n, 600 + a % 7 * 900, NOW - a % 7 * 40 * 86400) for a, n, *_ in GAMES]

    def schema(self, appid):
        from guide2achieve.services.steam_api import SchemaAchievement

        return [SchemaAchievement(api, name, "", False, f"{api}.png", f"{api}_g.png")
                for api, name, _pct, _got in self.lib[appid]]

    def player_achievements(self, appid):
        return {api: _unlock_time(appid, i) for i, (api, _n, _p, got) in enumerate(self.lib[appid]) if got}


class _Rarity:
    lib: dict = {}

    def percentages(self, appid):
        return {api: pct for api, _n, pct, _g in self.lib.get(appid, [])}


def sala_shot(app: QApplication, cache: Path, lib) -> QImage:
    from guide2achieve.app.settings import Settings
    from guide2achieve.services.icons import CoverCache, IconCache
    from guide2achieve.services.library_db import LibraryDb
    from guide2achieve.steam.account import SteamUser
    from guide2achieve.ui.gamepad import GamepadWatcher
    from guide2achieve.ui.sala.window import SalaContext, SalaWindow

    _Api.lib = _Rarity.lib = lib
    key = cache / "key"
    key.write_text("SYNTHETIC")
    ctx = SalaContext(user=SteamUser(76561197960265733, 5, "Ash"), sdir=cache, root=cache, lang="english",
                      rarity=_Rarity(), icons=IconCache(cache), covers=CoverCache(cache),
                      gamepad=GamepadWatcher([6, 3], pattern="/nonexistent/js*"), settings=Settings(),
                      save=lambda: None, key_path=key, api_factory=_Api,
                      db_factory=lambda steamid: LibraryDb(cache / "library.sqlite3"))
    w = SalaWindow(ctx)
    w.open()
    w.showNormal()  # the app opens maximized; a fixed size keeps the screenshots consistent
    w.resize(1600, 1000)  # wide enough for every overview section
    _wait(app, lambda: w._worker is not None and not w._worker.is_running() and w.banner_text() == "")
    _settle(app, 1.5)
    overview = w.grab().toImage()
    w.close()
    return overview


def banner() -> QImage:
    """Wordmark with the four trophies lined up from common to rarest.

    The banner carries its own night-sky card, so it reads the same on
    GitHub's light and dark themes.
    """
    w, h = 1280, 360
    img = QImage(w, h, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    sky = QLinearGradient(0, 0, 0, h)
    sky.setColorAt(0, QColor("#1b1f3a"))
    sky.setColorAt(1, QColor("#2c2650"))
    p.setPen(Qt.NoPen)
    p.setBrush(sky)
    p.drawRoundedRect(QRectF(0, 0, w, h), 24, 24)
    tiers = [(Tier.BRONZE, 96), (Tier.SILVER, 112), (Tier.GOLD, 128), (Tier.PLATINUM, 168)]
    gap, total = 36, sum(s for _, s in tiers) + 36 * 3
    x, base = (w - total) / 2, 200
    for tier, size in tiers:
        if tier is Tier.PLATINUM:
            halo = QRadialGradient(QPointF(x + size / 2, base - size / 2), size * 0.75)
            halo.setColorAt(0, QColor(184, 200, 255, 120))
            halo.setColorAt(1, QColor(184, 200, 255, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(halo)
            p.drawEllipse(QPointF(x + size / 2, base - size / 2), size * 0.75, size * 0.75)
        p.drawPixmap(QRectF(x, base - size, size, size).toRect(), trophy_pixmap(tier, size * 2))
        x += size + gap
    p.setPen(QColor("#eef0f6"))
    title = _font(64, QFont.Bold)
    title.setLetterSpacing(QFont.PercentageSpacing, 102)
    p.setFont(title)
    p.drawText(QRectF(0, 222, w, 80), Qt.AlignCenter, "Guide2Achieve")
    p.setPen(QColor(238, 240, 246, 180))
    p.setFont(_font(22))
    p.drawText(QRectF(0, 296, w, 36), Qt.AlignCenter, "Trophies for your Steam achievements on Linux")
    p.end()
    return img


def _virtual_screen(tmp: Path, width: int = 1600, height: int = 1000) -> None:
    config = tmp / "screen.json"
    config.write_text(json.dumps({"screens": [{"name": "readme", "x": 0, "y": 0, "width": width, "height": height,
                                               "logicalDpi": 96, "logicalBaseDpi": 96, "dpr": 1}]}))
    os.environ["QT_QPA_PLATFORM"] = f"offscreen:configfile={config}"


def main() -> None:
    screen_dir = tempfile.TemporaryDirectory()
    _virtual_screen(Path(screen_dir.name))
    app = QApplication.instance() or QApplication(sys.argv)
    strings.set_language("en")
    OUT.mkdir(parents=True, exist_ok=True)
    banner().save(str(OUT / "banner.png"))
    with tempfile.TemporaryDirectory() as tmp:
        cache = Path(tmp)
        (cache / "covers").mkdir()
        lib = build_library(cache)
        frames, still = notification_frames(cache)
        write_gif(frames, OUT / "notification.gif")
        # The open gold card, for viewers who turn off motion.
        still.save(str(OUT / "notification-still.png"))
        card = _gold(cache, "Lore Keeper", 0.4, "1006", "ACH_03.png")
        card.seek(4.0)
        edge = round(20 * card.scale)
        box = card.box_rect().toRect().adjusted(-edge, -edge, edge, edge)
        card.grab(box).save(str(OUT / "readme-trophy.png"))
        panel_shot(app, cache, lib).save(str(OUT / "panel.png"))
        sala_shot(app, cache, lib).save(str(OUT / "trophy-room.png"))
    del app
    screen_dir.cleanup()


if __name__ == "__main__":
    main()
    # Every file is saved by now. Qt's teardown of the leftover widgets and
    # worker threads can hang or crash offscreen, so skip it.
    sys.stdout.flush()
    os._exit(0)
