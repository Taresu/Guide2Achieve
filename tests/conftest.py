"""Fábricas de arquivos .bin sintéticos (nunca copiar arquivos reais da Steam)."""

from __future__ import annotations

import os

import pytest
import vdf


def _write(path, obj):
    path.write_bytes(vdf.binary_dumps(obj))
    # garante mtime diferente entre gravações seguidas no mesmo teste
    st = path.stat()
    bump = getattr(_write, "_n", 0) + 1
    _write._n = bump
    os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns + bump * 1_000_000))
    return path


@pytest.fixture
def make_schema(tmp_path):
    def make(appid: int, achs: list[dict]):
        stats: dict = {}
        for a in achs:
            names = {"english": a.get("en", a["name"]), "token": "X"}
            if a.get("br") is not None:
                names["brazilian"] = a["br"]
            block = stats.setdefault(str(a["stat"]), {"type": "4", "bits": {}})
            block["bits"][str(a["bit"])] = {
                "name": a["name"],
                "display": {
                    "name": names,
                    "desc": {"english": a.get("desc", "D")},
                    "hidden": str(a.get("hidden", 0)),
                    "icon": "i.jpg",
                    "icon_gray": "g.jpg",
                },
            }
        return _write(tmp_path / f"UserGameStatsSchema_{appid}.bin", {str(appid): {"stats": stats}})

    return make


@pytest.fixture
def make_userstats(tmp_path):
    def make(account_id: int, appid: int, blocks: dict):
        cache: dict = {"crc": 1, "PendingChanges": 0}
        for stat, b in blocks.items():
            cache[str(stat)] = {
                "data": b["data"],
                "AchievementTimes": {str(bit): ts for bit, ts in b.get("times", {}).items()},
            }
        return _write(tmp_path / f"UserGameStats_{account_id}_{appid}.bin", {"cache": cache})

    return make


def _def(api_name, stat, bit, en):
    from guide2achieve.steam.schema import AchievementDef

    return AchievementDef(api_name, stat, bit, {"english": en}, {"english": "D"}, False, "i.jpg", "g.jpg")


@pytest.fixture
def defA():
    return _def("A", 1, 0, "Elden Lord")


@pytest.fixture
def defs3():
    return [_def(f"A{b}", 1, b, f"Ach {b}") for b in range(3)]


@pytest.fixture(autouse=True)
def _default_language():
    """Every test starts and ends in English, the default language."""
    from guide2achieve import strings

    strings.set_language("en")
    yield
    strings.set_language("en")
