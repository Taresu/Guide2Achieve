"""Playback of the sound of each trophy tier."""

from __future__ import annotations

from pathlib import Path
from typing import Literal, get_args

from PySide6.QtCore import QObject, QUrl, QVariantAnimation
from PySide6.QtMultimedia import QSoundEffect

Kind = Literal["bronze", "silver", "gold", "platinum", "platinum_close"]


def assets_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "assets"


class SoundPlayer(QObject):
    def __init__(self, sounds_dir: Path, volume: float = 0.8, muted: bool = False) -> None:
        super().__init__()
        self.volume = 0.0
        self.muted = muted
        self._effects: dict[str, QSoundEffect] = {}
        self._fades: dict[str, QVariantAnimation] = {}
        for kind in get_args(Kind):
            eff = QSoundEffect(self)
            eff.setSource(QUrl.fromLocalFile(str(sounds_dir / f"{kind}.wav")))
            self._effects[kind] = eff
        self.set_volume(volume)

    def set_volume(self, v: float) -> None:
        self.volume = max(0.0, min(1.0, float(v)))
        for eff in self._effects.values():
            eff.setVolume(self.volume)

    def set_muted(self, m: bool) -> None:
        self.muted = bool(m)

    def play(self, kind: Kind) -> None:
        if not self.muted:
            self._play_effect(kind)

    def fade_out(self, kind: Kind, ms: int = 300) -> None:
        """Lowers a sound until it stops, and leaves its volume ready for the next time."""
        eff = self._effects[kind]
        fade = QVariantAnimation(self)
        fade.setDuration(ms)
        fade.setStartValue(1.0)
        fade.setEndValue(0.0)
        fade.valueChanged.connect(lambda k: eff.setVolume(self.volume * k))
        fade.finished.connect(lambda: self._end_fade(kind))
        self._end_fade(kind, stop=False)
        self._fades[kind] = fade
        fade.start()

    def _end_fade(self, kind: Kind, stop: bool = True) -> None:
        fade = self._fades.pop(kind, None)
        if fade is None:
            return
        fade.stop()
        fade.deleteLater()
        if stop:
            self._effects[kind].stop()
        self._effects[kind].setVolume(self.volume)

    def _play_effect(self, kind: Kind) -> None:
        eff = self._effects.get(kind)
        if eff is not None:
            self._end_fade(kind)
            eff.play()  # no audio device: Qt silently ignores it
