from datetime import datetime

from guide2achieve.core.panel_model import (
    Filter, RECENT, Sort, build_rows, format_ago, format_unlock_date, is_desc_visible, panel_stats, view_items,
)
from guide2achieve.core.tiers import Tier
from tests.helpers import d, rows3


def names(items, tier=None):
    return [i.row.api_name for i in items if i.row and (tier is None or i.tier is tier)]


def test_build_rows_tiers_and_unlock():
    r = {x.api_name: x for x in rows3()}
    assert r["G"].tier is Tier.GOLD and r["G"].unlocked_at == 100
    assert r["S"].tier is Tier.SILVER and r["S"].unlocked_at is None
    assert r["B"].unlocked_at == 0 and r["H"].hidden


def test_stats():
    s = panel_stats(rows3())
    assert (s.unlocked, s.total, s.percent) == (2, 4, 50)
    assert s.by_tier[Tier.GOLD] == (1, 1) and s.by_tier[Tier.BRONZE] == (1, 2) and s.by_tier[Tier.SILVER] == (0, 1)


def test_stats_empty():
    s = panel_stats([])
    assert (s.unlocked, s.total, s.percent) == (0, 0, 0)


def test_sections_order_and_default_sort():
    items = view_items(rows3(), Filter.ALL, Sort.DEFAULT, "", set(), set(), False)
    assert [(i.kind, i.tier, i.row.api_name if i.row else None) for i in items] == [
        ("section", Tier.BRONZE, None), ("row", Tier.BRONZE, "B"), ("row", Tier.BRONZE, "H"),
        ("section", Tier.SILVER, None), ("row", Tier.SILVER, "S"),
        ("section", Tier.GOLD, None), ("row", Tier.GOLD, "G")]
    assert items[0].count == (1, 2)


def test_platinum_section_only_when_mastered():
    rows = build_rows([d("A", 0, "A"), d("B", 1, "B")], {(1, 0): 5, (1, 1): 6}, {"A": 80.0, "B": 2.0}, "english")
    items = view_items(rows, Filter.ALL, Sort.DEFAULT, "", set(), set(), False)
    assert items[-1].kind == "section" and items[-1].tier is Tier.PLATINUM and items[-1].count == (1, 1)
    assert not any(i.tier is Tier.PLATINUM for i in view_items(rows3(), Filter.ALL, Sort.DEFAULT, "", set(), set(), False))


def test_filters():
    def n(f):
        return names(view_items(rows3(), f, Sort.DEFAULT, "", set(), set(), False))
    assert n(Filter.PENDING) == ["H", "S"]
    assert n(Filter.UNLOCKED) == ["B", "G"]
    assert n(Filter.HIDDEN) == ["H"]


def test_collapsed_section_shows_header_only():
    items = view_items(rows3(), Filter.ALL, Sort.DEFAULT, "", {Tier.BRONZE}, set(), False)
    assert items[0].kind == "section" and items[0].collapsed and items[0].count == (1, 2)
    assert items[1].kind == "section" and items[1].tier is Tier.SILVER


def test_rows_without_percent_sort_last_in_rarity():
    rows = build_rows([d("A", 0, "A"), d("B", 1, "B")], {}, {"A": 40.0}, "english")
    items = view_items(rows, Filter.ALL, Sort.RARITY, "", set(), set(), False)
    assert names(items) == ["A", "B"]
    assert all(i.tier is Tier.BRONZE for i in items)


def test_date_sort():
    rows = build_rows([d("A", 0, "A"), d("B", 1, "B"), d("C", 2, "C")], {(1, 0): 10, (1, 1): 50}, {}, "english")
    assert names(view_items(rows, Filter.ALL, Sort.DATE, "", set(), set(), False)) == ["B", "A", "C"]
    assert names(view_items(rows3(), Filter.ALL, Sort.DATE, "", set(), set(), False), Tier.BRONZE) == ["B", "H"]


def test_name_sort_accent_insensitive():
    rows = build_rows([d("A", 0, "Ébano"), d("B", 1, "abacate"), d("C", 2, "Zeta")], {}, {}, "english")
    assert names(view_items(rows, Filter.ALL, Sort.NAME, "", set(), set(), False)) == ["B", "A", "C"]


def test_search_accent_and_case_insensitive():
    rows = build_rows([d("A", 0, "Coração da padaria")], {}, {}, "english")
    for q in ("CORACAO", "padaria", "coração", "  Padaria "):
        assert names(view_items(rows, Filter.ALL, Sort.DEFAULT, q, set(), set(), False)) == ["A"]
    assert names(view_items(rows, Filter.ALL, Sort.DEFAULT, "xyz", set(), set(), False)) == []


def test_hidden_desc_not_searchable_until_revealed():
    def q(revealed, all_):
        return names(view_items(rows3(), Filter.ALL, Sort.DEFAULT, "spoiler", set(), revealed, all_))
    assert q(set(), False) == []
    assert q({"H"}, False) == ["H"] and q(set(), True) == ["H"]


def test_is_desc_visible():
    r = {x.api_name: x for x in rows3()}
    assert is_desc_visible(r["S"], set(), False)
    assert not is_desc_visible(r["H"], set(), False)
    assert is_desc_visible(r["H"], {"H"}, False) and is_desc_visible(r["H"], set(), True)


def test_format_unlock_date():
    assert format_unlock_date(0) == "Unlocked"
    assert format_unlock_date(int(datetime(2026, 11, 11, 12).timestamp())) == "Unlocked on 2026-11-11"


def test_labels():
    assert [f.label for f in Filter] == ["All", "Locked", "Unlocked", "Hidden"]
    assert [s.label for s in Sort] == ["Default", "Rarity", "Date", "Name"]


def test_section_count_uses_tier_totals_even_when_filtered():
    for f in (Filter.PENDING, Filter.UNLOCKED, Filter.HIDDEN):
        items = view_items(rows3(), f, Sort.DEFAULT, "", set(), set(), False)
        bronze = next(i for i in items if i.kind == "section" and i.tier is Tier.BRONZE)
        assert bronze.count == (1, 2)


def test_reverse_order():
    rows = build_rows([d("A", 0, "A"), d("B", 1, "B"), d("C", 2, "C")], {}, {"A": 40.0, "B": 45.0, "C": 35.0}, "english")
    assert names(view_items(rows, Filter.ALL, Sort.DEFAULT, "", set(), set(), False)) == ["B", "A", "C"]
    assert names(view_items(rows, Filter.ALL, Sort.DEFAULT, "", set(), set(), False, reverse=True)) == ["C", "A", "B"]


def test_sort_natural_direction():
    from guide2achieve.core.panel_model import is_descending

    assert is_descending(Sort.DEFAULT, False) and not is_descending(Sort.DEFAULT, True)
    assert not is_descending(Sort.RARITY, False) and is_descending(Sort.DATE, False) and not is_descending(Sort.NAME, False)


def test_tier_segments_proportional_and_skip_empty():
    from guide2achieve.core.panel_model import tier_segments

    segs = tier_segments(panel_stats(rows3()))  # bronze 1/2, prata 0/1, ouro 1/1
    assert [(t, round(share, 2), round(done, 2)) for t, share, done in segs] == [
        (Tier.BRONZE, 0.5, 0.5), (Tier.SILVER, 0.25, 0.0), (Tier.GOLD, 0.25, 1.0)]
    rows = build_rows([d("A", 0, "A")], {}, {"A": 80.0}, "english")  # bronze only
    assert [t for t, _, _ in tier_segments(panel_stats(rows))] == [Tier.BRONZE]
    assert tier_segments(panel_stats([])) == []


def test_recent_section_only_in_default_view():
    def recent(filt=Filter.ALL, sort=Sort.DEFAULT, query="", collapsed=frozenset(), **kw):
        items = view_items(rows, filt, sort, query, set(collapsed), set(), False, recent=3, **kw)
        return [i.row.api_name if i.row else "#" for i in items if i.recent]

    defs = [d(f"A{n}", n, f"Ach {n}") for n in range(6)]
    rows = build_rows(defs, {(1, 0): 10, (1, 1): 40, (1, 2): 20, (1, 3): 30, (1, 4): 0}, {}, "english")
    assert recent() == ["#", "A1", "A3", "A2"]                   # newest first; undated and locked stay out
    assert recent(collapsed={RECENT}) == ["#"]
    assert recent(filt=Filter.UNLOCKED) == recent(sort=Sort.DATE) == recent(query="ach") == recent(reverse=True) == []
    items = view_items(rows, Filter.ALL, Sort.DEFAULT, "", set(), set(), False, recent=3, new_since=20)
    assert {i.row.api_name for i in items if i.new} == {"A1", "A3"}
    assert sum(i.row is not None and not i.recent for i in items) == 6   # nothing leaves its tier
    assert panel_stats(rows).unlocked == 5


def test_format_ago():
    now = 1_800_000_000
    assert format_ago(now + 5, now) == format_ago(now - 59, now) == "Just now"
    assert format_ago(now - 36 * 60, now) == "36 min ago"
    assert format_ago(now - 3 * 3600, now) == "3 h ago"
    assert format_ago(now - 2 * 86400, now) == "2 d ago"
    assert format_ago(now - 8 * 86400, now) == format_unlock_date(now - 8 * 86400)
    assert format_ago(0, now) == "Unlocked"
