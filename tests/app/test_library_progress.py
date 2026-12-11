from guide2achieve.app.library_progress import attach_progress
from guide2achieve.core.progress import ManualProgress, MapEntry, Progress
from tests.ui.sala.helpers import ach


def test_attach_progress_fills_local_games_only(tmp_path, make_schema, make_userstats):
    make_schema(10, [{"stat": 1, "bit": 0, "name": "KILL", "progress": {"stat": "kills", "max": 100}},
                     {"stat": 1, "bit": 1, "name": "DONE"}], [{"id": 5, "name": "kills"}])
    make_userstats(7, 10, {1: {"data": 2, "times": {1: 9}}, 5: {"data": 37}})
    achs = [ach(10, "KILL", 5.0), ach(10, "DONE", 50.0, 9), ach(20, "OTHER", 5.0)]   # game 20: no local files
    out = attach_progress(achs, tmp_path, 7, {}, None)
    by = {a.api_name: a for a in out}
    assert by["KILL"].progress == Progress(37, 100, "steam")
    assert by["DONE"].progress is None and by["OTHER"].progress is None
    assert [a.api_name for a in out] == ["KILL", "DONE", "OTHER"]


def test_attach_progress_uses_map_and_manual_without_clearing(tmp_path, make_schema, make_userstats):
    make_schema(10, [{"stat": 1, "bit": 0, "name": "BOOKWORM"}, {"stat": 1, "bit": 1, "name": "GOT"}])
    make_userstats(7, 10, {1: {"data": 2, "times": {1: 9}}})
    manual = ManualProgress(tmp_path / "manual_progress.json")
    manual.step(10, "BOOKWORM", 4)
    manual.step(10, "GOT", 2)
    out = attach_progress([ach(10, "BOOKWORM", 5.0), ach(10, "GOT", 9.0, 9)], tmp_path, 7,
                          {10: {"BOOKWORM": MapEntry(None, 30)}}, manual)
    assert out[0].progress == Progress(4, 30, "manual")
    assert manual.get(10, "GOT") == 2                 # only the panel clears counts


def test_attach_progress_survives_unreadable_files(tmp_path, make_schema):
    make_schema(10, [{"stat": 1, "bit": 0, "name": "A"}])
    (tmp_path / "UserGameStats_7_10.bin").write_bytes(b"\x00\x01")
    out = attach_progress([ach(10, "A", 5.0)], tmp_path, 7, {}, None)
    assert out[0].progress is None


def test_attach_progress_unknown_for_games_without_files(tmp_path):
    from dataclasses import replace

    a = replace(ach(20, "COINS", 5.0), description="Have 1,000 coins")
    b = replace(ach(20, "DONE", 5.0, 9), description="Have 50 coins")
    out = attach_progress([a, b], tmp_path, 7, {}, None)
    assert out[0].progress == Progress(0, 1000, "unknown")
    assert out[1].progress is None                     # unlocked: nothing to track
