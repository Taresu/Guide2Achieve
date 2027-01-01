"""Playback of the sound of each trophy tier."""

from __future__ import annotations

from pathlib import Path
from typing import Literal, get_args

from PySide6.QtCore import QObject, QUrl
from PySide6.QtMultimedia import QSoundEffect

Kind = Literal["bronze", "silver", "gold", "platinum"]


def assets_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "assets"


class SoundPlayer(QObject):
    def __init__(self, sounds_dir: Path, volume: float = 0.8, muted: bool = False) -> None:
        super().__init__()
        self.volume = 0.0
        self.muted = muted
        self._effects: dict[str, QSoundEffect] = {}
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

    def _play_effect(self, kind: Kind) -> None:
        eff = self._effects.get(kind)
        if eff is not None:
            eff.play()  # no audio device: Qt silently ignores it
