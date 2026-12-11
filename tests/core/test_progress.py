from guide2achieve.core.progress import (
    ManualProgress, MapEntry, Progress, default_map_path, load_progress_map, resolve_progress,
)
from guide2achieve.steam.schema import AchievementDef, ProgressDef, StatDef


def _def(api: str, bit: int = 0, progress: ProgressDef | None = None) -> AchievementDef:
    return AchievementDef(api, 1, bit, {"english": api}, {}, False, "", "", progress)


KILLS = StatDef(5, "kills", 0)


def test_steam_link_wins():
    defs = [_def("KILL_100", progress=ProgressDef("kills", 0, 100))]
    got = resolve_progress(defs, {"kills": KILLS}, {5: 37.0}, {}, {"KILL_100": MapEntry(None, 30)}, {"KILL_100": 9})
    assert got == {"KILL_100": Progress(37, 100, "steam")}


def test_missing_value_uses_default():
    defs = [_def("RUNS", progress=ProgressDef("runs", 0, 50))]
    got = resolve_progress(defs, {"runs": StatDef(2, "runs", 3)}, {}, {}, {}, {})
    assert got["RUNS"] == Progress(3, 50, "steam")


def test_value_is_clamped_and_rounded():
    defs = [_def("A", 0, ProgressDef("kills", 0, 100)), _def("B", 1, ProgressDef("dist", 0, 50))]
    stats = {"kills": KILLS, "dist": StatDef(6, "dist", 0)}
    got = resolve_progress(defs, stats, {5: 150.0, 6: 12.6}, {}, {}, {})
    assert got["A"].current == 100
    assert got["B"].current == 13


def test_mapped_stat_used_when_no_link():
    got = resolve_progress([_def("KILL_50")], {"kills": KILLS}, {5: 12.0}, {}, {"KILL_50": MapEntry("kills", 50)}, {})
    assert got["KILL_50"] == Progress(12, 50, "mapped")


def test_mapped_stat_unknown_falls_back_to_manual():
    got = resolve_progress([_def("A")], {}, {}, {}, {"A": MapEntry("gone", 50)}, {"A": 4})
    assert got["A"] == Progress(4, 50, "manual")


def test_target_only_map_gives_manual_with_target():
    got = resolve_progress([_def("BOOKWORM")], {}, {}, {}, {"BOOKWORM": MapEntry(None, 30)}, {})
    assert got["BOOKWORM"] == Progress(0, 30, "manual")


def test_manual_without_target_only_after_counting():
    assert resolve_progress([_def("A")], {}, {}, {}, {}, {"A": 7})["A"] == Progress(7, None, "manual")
    assert resolve_progress([_def("A")], {}, {}, {}, {}, {}) == {}


def test_unlocked_has_no_progress():
    defs = [_def("A", 0, ProgressDef("kills", 0, 100))]
    assert resolve_progress(defs, {"kills": KILLS}, {5: 3.0}, {(1, 0): 123}, {}, {"A": 2}) == {}


def test_progress_text_and_fraction():
    assert Progress(37, 100, "steam").text() == "37/100"
    assert Progress(7, None, "manual").text() == "7"
    assert Progress(25, 100, "steam").fraction() == 0.25
    assert Progress(7, None, "manual").fraction() is None


def test_manual_store_roundtrip(tmp_path):
    m = ManualProgress(tmp_path / "manual_progress.json")
    assert m.step(292030, "BOOKWORM", 1) == 1
    assert m.step(292030, "BOOKWORM", -5) == 0
    m.step(292030, "BOOKWORM", 1)
    assert ManualProgress(tmp_path / "manual_progress.json").get(292030, "BOOKWORM") == 1
    m.clear(292030, "BOOKWORM")
    assert m.for_app(292030) == {}
    assert ManualProgress(tmp_path / "manual_progress.json").for_app(292030) == {}


def test_corrupt_manual_file_starts_empty(tmp_path):
    p = tmp_path / "manual_progress.json"
    p.write_text("{not json", encoding="utf-8")
    m = ManualProgress(p)
    assert m.for_app(1) == {}
    assert m.step(1, "A", 1) == 1


def test_shipped_map_loads_and_has_witcher3():
    m = load_progress_map(default_map_path())
    assert m[292030]["BOOKWORM"] == MapEntry(None, 30)
    assert m[292030]["THE_EVILEST_THING"] == MapEntry(None, 10)


def test_map_skips_comment_and_bad_entries(tmp_path):
    p = tmp_path / "map.json"
    p.write_text('{"_comment": "x", "10": {"A": {"stat": "kills", "target": 5}, "B": {"target": "x"}}}',
                 encoding="utf-8")
    assert load_progress_map(p) == {10: {"A": MapEntry("kills", 5)}}


def test_target_digits_with_separators():
    from guide2achieve.core.progress import target_from_text

    assert target_from_text("Have 1,000,000,000 coins") == 1_000_000_000
    assert target_from_text("Tenha 1.000.000 moedas") == 1_000_000
    assert target_from_text("Earn 1 000 gold") == 1000
    assert target_from_text("Kill 5 foes in under 10 seconds") == 5
    assert target_from_text("Reach level 35.") == 35
    assert target_from_text("Find every secret room") is None


def test_target_spelled_out():
    from guide2achieve.core.progress import target_from_text

    assert target_from_text("Win ten races") == 10
    assert target_from_text("Collect two million coins") == 2_000_000
    assert target_from_text("Junte dez mil moedas") == 10_000
    assert target_from_text("Acquire all the Abilities in one tree") is None
    assert target_from_text("Earn one million gold") == 1_000_000
    assert target_from_text("Kill 3 enemies with ten arrows") == 3      # the first number wins


def test_unknown_text_formats_thousands():
    assert Progress(0, 1_000_000_000, "unknown").text() == "?/1 billion (10⁹)"
    assert Progress(1500, 2000, "steam").text() == "1,500/2,000"
    assert Progress(37, 100, "steam").text() == "37/100"


def test_resolve_unknown_and_manual_with_desc_target():
    descs = {"COINS": "Have 1,000,000,000 coins", "RACES": "Win 50 races", "ROOM": "Find every room"}
    defs = [_def("COINS", 0), _def("RACES", 1), _def("ROOM", 2)]
    got = resolve_progress(defs, {}, {}, {}, {}, {"RACES": 3}, descs=descs)
    assert got["COINS"] == Progress(0, 1_000_000_000, "unknown")
    assert got["RACES"] == Progress(3, 50, "manual")
    assert "ROOM" not in got


def test_hidden_achievements_show_their_counter():
    # the description stays concealed in the UI; the counter is a clue for the player
    got = resolve_progress([_def("H"), _def("M", 1)], {}, {}, {}, {}, {"M": 2},
                           descs={"H": "Kill 5 bosses", "M": "Find 9 relics"}, hidden={"H", "M"})
    assert got["H"] == Progress(0, 5, "unknown")
    assert got["M"] == Progress(2, 9, "manual")


def test_map_target_beats_description():
    got = resolve_progress([_def("B")], {}, {}, {}, {"B": MapEntry(None, 30)}, {}, descs={"B": "Read 99 books"})
    assert got["B"] == Progress(0, 30, "manual")


def test_manual_save_error_keeps_count_in_memory(tmp_path, monkeypatch):
    import guide2achieve.core.progress as progress

    m = ManualProgress(tmp_path / "manual_progress.json")

    def boom(path, data):
        raise OSError("locked by antivirus")

    monkeypatch.setattr(progress, "atomic_write", boom)
    assert m.step(1, "A", 1) == 1                    # no exception escapes
    assert m.get(1, "A") == 1


def test_manual_store_is_thread_safe(tmp_path):
    import threading

    m = ManualProgress(tmp_path / "manual_progress.json")
    errors = []

    def stepper(appid):
        try:
            for i in range(200):
                m.step(appid, f"A{i}", 1)
        except Exception as e:  # noqa: BLE001
            errors.append(e)

    def clearer():
        try:
            for i in range(200):
                m.clear(1, f"A{i}")
                m.for_app(2)
        except Exception as e:  # noqa: BLE001
            errors.append(e)

    threads = [threading.Thread(target=stepper, args=(a,)) for a in (1, 2, 3)] + [threading.Thread(target=clearer)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
    assert ManualProgress(tmp_path / "manual_progress.json").for_app(3) == m.for_app(3)


def test_manual_step_respects_limit(tmp_path):
    m = ManualProgress(tmp_path / "manual_progress.json")
    m.step(1, "A", 5, limit=3)
    assert m.get(1, "A") == 3


def test_progress_tip_only_for_unknown():
    from guide2achieve import strings
    from guide2achieve.core.progress import progress_tip

    assert progress_tip(Progress(0, 5, "unknown"), can_count=True) == strings.PROGRESS_UNKNOWN_HELP
    assert progress_tip(Progress(1, 5, "manual")) == ""
    assert progress_tip(None) == ""


def test_target_digits_with_large_scale_words():
    from guide2achieve.core.progress import target_from_text

    assert target_from_text("Make 10 octillion cookies just from alchemy labs.") == 10 * 10**27
    assert target_from_text("Bake 1 undecillion cookies in one ascension.") == 10**36
    assert target_from_text("Have 1.5 million coins") == 1_500_000
    assert target_from_text("Asse 2 quatrilhões de cookies") == 2 * 10**15
    assert target_from_text("Have 150 idleverses.") == 150
    assert target_from_text("Bake one quintillion cookies") == 10**18


def test_huge_targets_keep_the_scale_name():
    assert Progress(0, 10 * 10**27, "unknown").text() == "?/10 octillion (10²⁸)"
    assert Progress(0, 10**36, "unknown").text() == "?/1 undecillion (10³⁶)"
    assert Progress(3, 15 * 10**17, "manual").text() == "3/1.5 quintillion (1.5 × 10¹⁸)"
    assert Progress(0, 123456789 * 10**10, "unknown").text() == "?/1.23456789 quintillion (1.23456789 × 10¹⁸)"
    assert Progress(0, 10**66, "unknown").text() == "?/1 unvigintillion (10⁶⁶)"
    assert Progress(0, 10**400, "unknown").text() == "?/10⁴⁰⁰"                   # past every name: power only
    assert Progress(0, 100 * 10**12, "unknown").text() == "?/100 trillion (10¹⁴)"
    assert Progress(0, 999_999, "unknown").text() == "?/999,999"
    assert Progress(0, 1_500_000, "unknown").text() == "?/1.5 million (1.5 × 10⁶)"


def test_target_names_past_vigintillion():
    from guide2achieve.core.progress import target_from_text

    assert target_from_text("Bake 1 unvigintillion cookies") == 10**66
    assert target_from_text("Bake 3 trigintillion cookies") == 3 * 10**93
    assert target_from_text("Bake 1 centillion cookies") == 10**303

def test_portuguese_scale_names_and_powers():
    from guide2achieve import strings

    strings.set_language("pt-BR")
    try:
        assert Progress(0, 10 * 10**27, "unknown").text() == "?/10 octilhões (10²⁸)"
        assert Progress(0, 15 * 10**17, "unknown").text() == "?/1,5 quintilhão (1,5 × 10¹⁸)"
        assert Progress(0, 10**66, "unknown").text() == "?/10⁶⁶"
        assert Progress(0, 100 * 10**12, "unknown").text() == "?/100 trilhões (10¹⁴)"
        assert Progress(0, 10**9, "unknown").text() == "?/1 bilhão (10⁹)"
    finally:
        strings.set_language("en")


def test_manual_counting_only_up_to_100():
    from guide2achieve.core.progress import MANUAL_LIMIT, can_count_by_hand

    assert MANUAL_LIMIT == 100
    assert can_count_by_hand(None)
    assert can_count_by_hand(Progress(0, 100, "unknown"))
    assert not can_count_by_hand(Progress(0, 101, "unknown"))
    assert not can_count_by_hand(Progress(0, 10**33, "unknown"))
    assert can_count_by_hand(Progress(3, 500, "manual"))        # curated target: the map decided it
    assert not can_count_by_hand(Progress(3, 100, "steam"))


def test_large_description_target_ignores_a_saved_count():
    descs = {"BIG": "Have 5,000 coins", "SMALL": "Win 50 races"}
    got = resolve_progress([_def("BIG"), _def("SMALL", 1)], {}, {}, {}, {}, {"BIG": 3, "SMALL": 3}, descs=descs)
    assert got["BIG"] == Progress(0, 5000, "unknown")
    assert got["SMALL"] == Progress(3, 50, "manual")


def test_tip_depends_on_whether_it_can_be_counted():
    from guide2achieve import strings
    from guide2achieve.core.progress import progress_tip

    assert progress_tip(Progress(0, 50, "unknown"), can_count=True) == strings.PROGRESS_UNKNOWN_HELP
    assert progress_tip(Progress(0, 5000, "unknown"), can_count=True) == strings.PROGRESS_UNKNOWN_HELP_NOCOUNT


def test_spelled_numbers_one_to_a_hundred():
    from guide2achieve.core.progress import target_from_text

    assert target_from_text("Find twenty-one relics") == 21
    assert target_from_text("Find twenty one relics") == 21
    assert target_from_text("Win ninety-nine races") == 99
    assert target_from_text("Defeat one hundred foes") == 100
    assert target_from_text("Defeat a hundred foes") == 100
    assert target_from_text("Encontre vinte e um relíquias") == 21
    assert target_from_text("Vença noventa e nove corridas") == 99
    assert target_from_text("Derrote cem inimigos") == 100
    assert target_from_text("Derrote dezesseis chefes") == 16
    assert target_from_text("Find seventeen gems") == 17
    assert target_from_text("Kill thirty enemies and twelve bosses") == 30
    assert target_from_text("in one tree") is None                     # a lone "one" is not a target
    assert target_from_text("Find forty-two") == 42


def test_target_ignores_numbers_glued_to_letters_units_or_times():
    from guide2achieve.core.progress import target_from_text

    assert target_from_text("Get 10K kills") == 10_000
    assert target_from_text("Get 5k points") == 5_000
    assert target_from_text("Score 2.5k") == 2_500
    assert target_from_text("Kill 1M enemies") == 1_000_000
    for text in ("Destroy a C4 charge", "Use the M4A1", "Find R2-D2", "Win 1v1", "Finish 1st",
                 "Play on 31st December", "Beat the level in under 1:30", "Finish in under 10:00",
                 "Deal 1.5x damage", "Win a match on Patch 1.0", "Reach -5 degrees", "Beat World 1-1",
                 "Chegue em 1º lugar", "Get 100% completion"):
        assert target_from_text(text) is None, text
    assert target_from_text("Destroy a C4 charge 20 times") == 20        # the next clean number counts
    assert target_from_text("Kill 25 enemies in 1:30") == 25


def test_spelled_hundreds():
    from guide2achieve.core.progress import target_from_text

    assert target_from_text("Defeat one hundred and fifty foes") == 150
    assert target_from_text("Defeat two hundred fifty foes") == 250
    assert target_from_text("Derrote cento e vinte inimigos") == 120
    assert target_from_text("Derrote duzentos e cinquenta inimigos") == 250
    assert target_from_text("Junte quinhentas moedas") == 500
    assert target_from_text("Junte dois mil e quinhentos pontos") == 2500


def test_absurd_number_does_not_raise():
    from guide2achieve.core.progress import format_count, target_from_text

    assert target_from_text("Have " + "9" * 5000 + " coins") is None
    assert format_count(10 ** 5000).startswith("10")


def test_tip_without_counting_never_promises_buttons():
    from guide2achieve import strings
    from guide2achieve.core.progress import progress_tip

    assert progress_tip(Progress(0, 50, "unknown"), can_count=False) == strings.PROGRESS_UNKNOWN_HELP_NOCOUNT
    assert progress_tip(Progress(0, 50, "unknown"), can_count=True) == strings.PROGRESS_UNKNOWN_HELP


def test_target_span_marks_the_amount_in_the_text():
    from guide2achieve.core.progress import highlight_parts

    assert highlight_parts("Have 1,000,000,000 coins") == [("Have ", False), ("1,000,000,000", True), (" coins", False)]
    assert highlight_parts("Bake 1 decillion cookies.") == [("Bake ", False), ("1 decillion", True), (" cookies.", False)]
    assert highlight_parts("Get 10K kills") == [("Get ", False), ("10K", True), (" kills", False)]
    assert highlight_parts("Defeat one hundred and fifty foes") == [
        ("Defeat ", False), ("one hundred and fifty", True), (" foes", False)]
    assert highlight_parts("Vença vinte e um jogos") == [("Vença ", False), ("vinte e um", True), (" jogos", False)]
    assert highlight_parts("Find every secret room") == [("Find every secret room", False)]
    assert highlight_parts("") == []


def test_huge_decimal_part_does_not_raise():
    from guide2achieve.core.progress import target_from_text

    assert target_from_text("Get 1." + "5" * 5000 + "k coins") is None
    target_from_text("Get 1." + "5" * 5000 + " million coins")          # no ValueError


def _read_back(text: str, lang: str) -> tuple[int, int | None]:
    """Turns "1,5 quintilhão (1,5 × 10¹⁸)" back into numbers: (value from the name, value from the power)."""
    import re
    from fractions import Fraction

    from guide2achieve import strings

    sup = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
    dec, thou = strings.DECIMAL_SEP, strings.THOUSANDS_SEP

    def num(s: str) -> Fraction:
        s = s.replace(thou, "").replace(dec, ".")
        return Fraction(s)

    def power(s: str) -> int:
        m = re.fullmatch(r"(?:(\S+) × )?10(\S+)", s)
        mant = num(m.group(1)) if m.group(1) else Fraction(1)
        value = mant * 10 ** int(m.group(2).translate(sup))
        assert value.denominator == 1, s
        return int(value)

    m = re.fullmatch(r"(\S+) (\S+) \((.+)\)", text)
    if not m:
        if "10" in text and ("×" in text or text.translate(sup) != text):
            return power(text), None
        return int(num(text)), None
    names = {w: 10 ** (6 + 3 * i) for i, pair in enumerate(strings.SCALES + strings.LARGE_SCALES) for w in pair}
    named = num(m.group(1)) * names[m.group(2)]
    assert named.denominator == 1, text
    return int(named), power(m.group(3))


def test_names_and_powers_add_up_to_the_number():
    import random

    from guide2achieve import strings
    from guide2achieve.core.progress import format_count

    rnd = random.Random(42)
    samples = [10 ** e for e in range(0, 340)] + [15 * 10 ** 17, 123456789 * 10 ** 10, 999_999, 1_000_001,
                                                 2 * 10 ** 15 + 1, 10 ** 303 * 7]
    samples += [rnd.randrange(1, 10 ** rnd.randrange(1, 320)) for _ in range(3000)]
    for lang in ("en", "pt-BR"):
        strings.set_language(lang)
        try:
            for n in samples:
                text = format_count(n)
                named, powered = _read_back(text, lang)
                assert named == n, (lang, n, text)
                if powered is not None:
                    assert powered == n, (lang, n, text)
        finally:
            strings.set_language("en")
