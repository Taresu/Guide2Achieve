from guide2achieve.core.detector import StatsDiffer
from guide2achieve.ui.watcher import StatsWatcher


def test_watcher_emits_on_file_change(qtbot, tmp_path, make_userstats, defs3):
    make_userstats(5, 10, {1: {"data": 0, "times": {}}})
    d = StatsDiffer(tmp_path, 5, lambda a: defs3, now=lambda: 10_000)
    d.prime()
    w = StatsWatcher(d, tmp_path, poll_ms=100)
    w.start()
    with qtbot.waitSignal(w.events, timeout=3000) as sig:
        make_userstats(5, 10, {1: {"data": 1, "times": {0: 9_999}}})
    assert sig.args[0][0].api_name == "A0"
    w.stop()


def test_stats_changed_emits_appid_on_rewrite(qtbot, tmp_path, make_userstats, defs3):
    make_userstats(5, 10, {1: {"data": 0, "times": {}}})
    d = StatsDiffer(tmp_path, 5, lambda a: defs3, now=lambda: 10_000)
    d.prime()
    w = StatsWatcher(d, tmp_path, poll_ms=100)
    seen = []
    w.stats_changed.connect(seen.append)
    w._scan()                                        # first scan only records
    assert seen == []
    make_userstats(5, 10, {1: {"data": 0, "times": {}}, 7: {"data": 3}})   # a stat changed, no unlock
    w._scan()
    w._scan()                                        # unchanged since: no repeat
    assert seen == [10]
