"""Renders an MP4 of the four notifications, with their sounds, using the app's own drawing code and synthetic data.

Usage: uv run python tools/make_trophy_video.py OUTPUT.mp4 [en|pt-BR]
Renders offscreen on a virtual 1920×1080 screen at 60 frames per second. Needs ffmpeg.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication

from make_readme_media import _virtual_screen, build_library, strings
from video_scene import Valley

from guide2achieve.core.journey import Journey, Rare
from guide2achieve.core.presenter import TrophyNotification, _rarity_detail
from guide2achieve.core.reveal import BEATS, PLATINUM_CLOSE, edge_light
from guide2achieve.core.tiers import Tier, format_percent
from guide2achieve.ui.platinum import PlatinumScene
from guide2achieve.ui.sound import assets_dir
from guide2achieve.ui.toast import TrophyToast

W, H, FPS = 1920, 1080, 60
GAP = 0.7
READ = 3.2            # seconds of the open card, which waits 10 in the app
PLATINUM_STAY = 15.0  # until the player closes it
VOLUME = 0.8          # the app's own
TROPHIES = ((Tier.BRONZE, 62.0, "1002", "ACH_04.png"), (Tier.SILVER, 12.4, "1003", "ACH_06.png"),
            (Tier.GOLD, 3.2, "1001", "ACH_07.png"))
NAMES = {
    "en": ("First Delivery", "Echo in the Pines", "Ember Warden", "Keeper of the Last Light", "No Lantern Left Behind", "First Spark"),
    "pt-BR": ("Primeira entrega", "Eco entre os pinheiros", "Guardião das brasas", "Guardião da última luz",
              "Nenhuma lanterna para trás", "Primeira faísca"),
}


def steps(a: float, b: float) -> list[float]:
    return [a + k / FPS for k in range(round((b - a) * FPS))]


class Film:
    """Frames go straight to ffmpeg; the sounds are mixed at the moments they started."""

    def __init__(self, out: Path, silent: Path) -> None:
        self.out, self.silent, self.count, self.sounds = out, silent, 0, []
        self._ffmpeg = subprocess.Popen(
            [shutil.which("ffmpeg") or "ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
             "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
             "-threads", "4", str(silent)], stdin=subprocess.PIPE)

    def add(self, img: QImage) -> None:
        self._ffmpeg.stdin.write(img.constBits())
        self.count += 1

    def sound(self, name: str) -> None:
        self.sounds.append((assets_dir() / "sounds" / f"{name}.wav", round(1000 * self.count / FPS)))

    def finish(self) -> None:
        self._ffmpeg.stdin.close()
        if self._ffmpeg.wait():
            raise SystemExit("ffmpeg failed")
        args, parts = [], []
        for i, (path, at) in enumerate(self.sounds, 1):
            args += ["-i", str(path)]
            parts.append(f"[{i}]volume={VOLUME},adelay={at}:all=1[s{i}]")
        mix = "".join(f"[s{i}]" for i in range(1, len(self.sounds) + 1))
        graph = ";".join([*parts, f"{mix}amix=inputs={len(self.sounds)}:normalize=0,apad[a]"])
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(self.silent), *args, "-filter_complex", graph,
                        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-t", f"{self.count / FPS:.3f}", "-movflags", "+faststart", str(self.out)], check=True)


def main(out: Path, lang: str) -> None:
    strings.set_language(lang)
    names = NAMES[lang]
    with tempfile.TemporaryDirectory() as tmp:
        cache = Path(tmp)
        (cache / "covers").mkdir()
        build_library(cache)
        icons = cache / "icons" / "1001"
        valley = Valley()
        film = Film(out, cache / "silent.mp4")

        def still(seconds: float) -> None:
            for _ in steps(0, seconds):
                film.add(valley.paint(film.count / FPS))

        still(GAP)
        for (tier, percent, game, icon), name in zip(TROPHIES, names):
            toast = TrophyToast(TrophyNotification("trophy", name, "", _rarity_detail(percent), tier,
                                                   cache / "icons" / game / icon, percent=percent))
            toast.accept_clicks()
            light = toast.light  # only Gold has one
            beats = BEATS[tier]
            film.sound(tier.value)
            for t in steps(0, beats.hit + READ) + steps(beats.close - 0.1, beats.end):
                toast.seek(t)
                img = valley.paint(film.count / FPS)
                p = QPainter(img)
                if light is not None and edge_light(tier, t) > 0:
                    light.set_strength(edge_light(tier, t))
                    p.drawPixmap(W - light.width(), 0, light.grab())
                p.drawPixmap(W - toast.width(), 0, toast.grab())
                p.end()
                film.add(img)
            still(GAP)
        detail = strings.DETAIL_SEP.join((strings.PLATINUM_COUNT.format(n=48),
                                          strings.PLATINUM_RARITY.format(pct=format_percent(1.9))))
        scene_p = PlatinumScene(TrophyNotification(
            "platinum", strings.PLATINUM_TITLE, "Lanterns of Vael", detail, Tier.PLATINUM, None,
            journey=Journey(48, 2538, 64, 37, (Rare(names[3], 1.9, icons / "ACH_03.png"), Rare(names[2], 3.2, icons / "ACH_07.png"),
                                               Rare(names[4], 6.4, icons / "ACH_05.png")),
                            (names[5], 1767268800), (names[3], 1772712000))), keyboard=False)
        scene_p.accept_clicks()
        film.sound("platinum")
        for t in steps(0, PLATINUM_STAY + PLATINUM_CLOSE):
            if t >= PLATINUM_STAY and scene_p._left is None:
                scene_p._left = t
                film.sound("platinum_close")
            scene_p.seek(t)
            img = valley.paint(film.count / FPS)
            p = QPainter(img)
            p.drawPixmap((W - scene_p.width()) // 2, (H - scene_p.height()) // 2, scene_p.grab())
            p.end()
            film.add(img)
        still(1.2)
        film.finish()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as screen:
        _virtual_screen(Path(screen), W, H)
        app = QApplication(sys.argv)
        main(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "en")
    sys.stdout.flush()
    os._exit(0)  # Qt's teardown of the leftover widgets can hang offscreen
