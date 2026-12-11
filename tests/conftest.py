"""Factories for synthetic .bin files (never copy real Steam files)."""

from __future__ import annotations

import os

import pytest
import vdf


def _write(path, obj):
    path.write_bytes(vdf.binary_dumps(obj))
    # ensures a different mtime between consecutive writes in the same test
    st = path.stat()
    bump = getattr(_write, "_n", 0) + 1
    _write._n = bump
    os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns + bump * 1_000_000))
    return path


@pytest.fixture
def make_schema(tmp_path):
    def make(appid: int, achs: list[dict], stats_defs: list[dict] | None = None):
        stats: dict = {}
        for st in stats_defs or []:
            stats[str(st["id"])] = {"type": st.get("type", "INT"), "name": st["name"], "default": st.get("default", 0)}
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
            if "progress" in a:
                pr = a["progress"]
                block["bits"][str(a["bit"])]["progress"] = {
                    "min_val": pr.get("min", 0), "max_val": pr["max"],
                    "value": {"operation": pr.get("operation", "statvalue"), "operand1": pr["stat"]},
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
