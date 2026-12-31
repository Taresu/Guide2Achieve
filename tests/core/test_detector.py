import logging

from guide2achieve.core.detector import PlatinumEvent, StatsDiffer, UnlockEvent

NOW = 10_000


def differ(tmp_path, defs, **kw):
    return StatsDiffer(tmp_path, 5, lambda appid: defs, now=lambda: NOW, **kw)


def names(events):
    return [e.api_name for e in events if isinstance(e, UnlockEvent)]


def test_new_bit_emits_unlock(tmp_path, make_userstats, defs3):
    p = make_userstats(5, 10, {1: {"data": 0b001, "times": {0: 9_000}}})
    d = differ(tmp_path, defs3); d.prime()
    make_userstats(5, 10, {1: {"data": 0b011, "times": {0: 9_000, 1: 9_990}}})
    ev = d.check(p)
    assert names(ev) == ["A1"] and ev[0].unlocked_at == 9_990 and ev[0].achievement is defs3[1]
    assert d.check(p) == []  # doesn't repeat


def test_completing_all_emits_platinum_last(tmp_path, make_userstats, defs3):
    p = make_userstats(5, 10, {1: {"data": 0b011, "times": {0: 9_900, 1: 9_900}}})
    d = differ(tmp_path, defs3); d.prime()
    make_userstats(5, 10, {1: {"data": 0b111, "times": {0: 9_900, 1: 9_900, 2: 9_995}}})
    ev = d.check(p)
    assert [type(e) for e in ev] == [UnlockEvent, PlatinumEvent]
    assert ev[-1] == PlatinumEvent(10, 3)


def test_multiple_unlocks_sorted_by_time(tmp_path, make_userstats, defs3):
    p = make_userstats(5, 10, {1: {"data": 0b000, "times": {}}})
    d = differ(tmp_path, defs3); d.prime()
    make_userstats(5, 10, {1: {"data": 0b101, "times": {0: 9_991, 2: 9_995}}})
    assert names(d.check(p)) == ["A0", "A2"]


def test_old_unlocks_are_not_notified(tmp_path, make_userstats, defs3):
    d = differ(tmp_path, defs3); d.prime()  # file doesn't exist yet
    p = make_userstats(5, 10, {1: {"data": 0b111, "times": {0: 1_000, 1: 2_000, 2: 3_000}}})
    assert d.check(p) == []  # nem Platina


def test_bit_without_time_on_new_file_is_ignored(tmp_path, make_userstats, defs3):
    d = differ(tmp_path, defs3); d.prime()
    p = make_userstats(5, 10, {1: {"data": 0b1, "times": {}}})
    assert d.check(p) == []


def test_bit_without_time_on_known_file_is_notified(tmp_path, make_userstats, defs3):
    p = make_userstats(5, 10, {1: {"data": 0, "times": {}}})
    d = differ(tmp_path, defs3); d.prime()
    make_userstats(5, 10, {1: {"data": 0b1, "times": {}}})
    assert names(d.check(p)) == ["A0"]


def test_corrupt_file_keeps_snapshot_and_recovers(tmp_path, make_userstats, defs3):
    p = make_userstats(5, 10, {1: {"data": 0b001, "times": {0: 9_000}}})
    d = differ(tmp_path, defs3); d.prime()
    p.write_bytes(b"\x00partial")
    assert d.check(p) == []
    make_userstats(5, 10, {1: {"data": 0b011, "times": {0: 9_000, 1: 9_999}}})
    assert names(d.check(p)) == ["A1"]


def test_other_account_files_ignored(tmp_path, make_userstats, defs3):
    d = differ(tmp_path, defs3); d.prime()
    p = make_userstats(6, 10, {1: {"data": 0b1, "times": {0: 9_999}}})
    assert d.check(p) == [] and d.scan() == []


def test_plain_stat_changes_are_ignored(tmp_path, make_userstats, defs3):
    p = make_userstats(5, 10, {1: {"data": 0, "times": {}}, 3: {"data": 87}})
    d = differ(tmp_path, defs3); d.prime()
    make_userstats(5, 10, {1: {"data": 0, "times": {}}, 3: {"data": 0b1111111}})
    assert d.check(p) == []


def test_missing_schema_defers_until_schema_exists(tmp_path, make_userstats, defs3):
    available = {"ok": False}

    def schema_for(appid):
        if not available["ok"]:
            raise FileNotFoundError
        return defs3

    p = make_userstats(5, 10, {1: {"data": 0, "times": {}}})
    d = StatsDiffer(tmp_path, 5, schema_for, now=lambda: NOW); d.prime()
    make_userstats(5, 10, {1: {"data": 0b1, "times": {0: 9_999}}})
    assert d.check(p) == []
    available["ok"] = True
    assert names(d.check(p)) == ["A0"]


def test_scan_picks_up_changed_files(tmp_path, make_userstats, defs3):
    make_userstats(5, 10, {1: {"data": 0, "times": {}}})
    d = differ(tmp_path, defs3); d.prime()
    assert d.scan() == []
    make_userstats(5, 10, {1: {"data": 0b10, "times": {1: 9_999}}})
    assert names(d.scan()) == ["A1"]
    assert d.scan() == []


def test_stray_file_name_does_not_break_prime_or_scan(tmp_path, make_userstats, defs3):
    import vdf

    (tmp_path / "UserGameStats_5_x.bin").write_bytes(vdf.binary_dumps({"cache": {"1": {"data": 1}}}))
    p = make_userstats(5, 10, {1: {"data": 0, "times": {}}})
    d = differ(tmp_path, defs3)
    d.prime()
    make_userstats(5, 10, {1: {"data": 1, "times": {0: 9_999}}})
    assert names(d.scan()) == ["A0"]


def test_missing_schema_is_logged_once(tmp_path, caplog, make_userstats):
    def no_schema(appid):
        raise FileNotFoundError("schema")

    make_userstats(5, 10, {1: {"data": 1, "times": {0: 9_999}}})
    d = StatsDiffer(tmp_path, 5, no_schema, now=lambda: 10_000)
    with caplog.at_level(logging.WARNING, logger="guide2achieve"):
        d.scan()
        d.scan()  # the scan repeats every 2 s: it must not flood the log
    assert len(caplog.records) == 1 and "10" in caplog.text
