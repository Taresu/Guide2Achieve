import vdf

from guide2achieve.steam.schema import load_schema, schema_path


def test_loads_achievements_sorted(make_schema):
    p = make_schema(10, [{"stat": 2, "bit": 0, "name": "B", "en": "Bee"},
                         {"stat": 1, "bit": 5, "name": "A", "en": "Ay", "hidden": 1}])
    defs = load_schema(p, 10)
    assert [d.api_name for d in defs] == ["A", "B"]
    assert (defs[0].stat_id, defs[0].bit, defs[0].hidden) == (1, 5, True)
    assert defs[1].hidden is False and defs[0].icon == "i.jpg" and defs[0].icon_gray == "g.jpg"


def test_name_language_fallback(make_schema):
    p = make_schema(10, [{"stat": 1, "bit": 0, "name": "A", "en": "Ay", "br": "Ei"}])
    d = load_schema(p, 10)[0]
    assert d.name("brazilian") == "Ei"
    assert d.name("german") == "Ay"
    assert d.desc("german") == "D"


def test_display_name_as_plain_string(tmp_path):
    raw = {"7": {"stats": {"1": {"bits": {"0": {"name": "A", "display": {"name": "Plain", "desc": "D", "hidden": "0", "icon": "", "icon_gray": ""}}}}}}}
    p = tmp_path / "s.bin"
    p.write_bytes(vdf.binary_dumps(raw))
    assert load_schema(p, 7)[0].name("english") == "Plain"


def test_name_falls_back_to_api_name(tmp_path):
    raw = {"7": {"stats": {"1": {"bits": {"0": {"name": "API_X", "display": {"name": {"token": "T"}}}}}}}}
    p = tmp_path / "s.bin"
    p.write_bytes(vdf.binary_dumps(raw))
    d = load_schema(p, 7)[0]
    assert d.name("english") == "API_X" and d.desc("english") == ""


def test_stats_without_bits_are_ignored(tmp_path):
    raw = {"7": {"stats": {"3": {"name": "kills", "type": "1"}}}}
    p = tmp_path / "s.bin"
    p.write_bytes(vdf.binary_dumps(raw))
    assert load_schema(p, 7) == []


def test_schema_path(tmp_path):
    assert schema_path(tmp_path, 42) == tmp_path / "UserGameStatsSchema_42.bin"


def test_schema_game_name(tmp_path):
    from guide2achieve.steam.schema import schema_game_name

    p = tmp_path / "s.bin"
    p.write_bytes(vdf.binary_dumps({"7": {"version": "1", "gamename": "Hades", "stats": {}}}))
    assert schema_game_name(p, 7) == "Hades"
    p.write_bytes(vdf.binary_dumps({"7": {"gamename": "ValveTestApp7", "stats": {}}}))
    assert schema_game_name(p, 7) is None
    p.write_bytes(vdf.binary_dumps({"7": {"stats": {}}}))
    assert schema_game_name(p, 7) is None
    assert schema_game_name(tmp_path / "nope.bin", 7) is None
