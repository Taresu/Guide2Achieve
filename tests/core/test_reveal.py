from dataclasses import astuple

import pytest

from guide2achieve.core.reveal import BEATS, PLATINUM_TOLD, Beats, arrival, edge_light, journey_state, platinum_state, toast_state
from guide2achieve.core.tiers import Tier

TIERS = (Tier.BRONZE, Tier.SILVER, Tier.GOLD)


def test_beats_match_the_design():
    assert BEATS[Tier.BRONZE] == Beats(1.1, 1.4, 11.4, 13.2)
    assert BEATS[Tier.SILVER] == Beats(1.3, 1.6, 11.6, 13.5)
    assert BEATS[Tier.GOLD] == Beats(2.2, 2.5, 12.5, 14.5, burst=1.3)


@pytest.mark.parametrize("tier", TIERS)
def test_reveal_order(tier):
    b = BEATS[tier]
    start, opening = toast_state(tier, 0), toast_state(tier, b.open)
    assert start.trophy == 0 and start.box == 0
    assert opening.trophy == 1 and opening.entrance == 1 and opening.box == 0 and opening.text == 0
    assert toast_state(tier, b.hit).box == 1  # fully open exactly on the second hit
    assert toast_state(tier, b.hit).text == 0
    held = toast_state(tier, b.close)
    assert (held.box, held.text, held.icon, held.trophy) == (1, 1, 1, 0)
    last = toast_state(tier, b.close + 0.4)  # box shut, trophy back for the last shine
    assert last.box == 0 and last.trophy == 1 and last.icon == 0
    assert toast_state(tier, b.end).trophy == 0


@pytest.mark.parametrize("tier", TIERS)
def test_trophy_returns_long_enough_to_be_seen(tier):
    b = BEATS[tier]
    whole = [t / 100 for t in range(round(b.close * 100), round(b.end * 100)) if toast_state(tier, t / 100).trophy == 1]
    assert whole[-1] - whole[0] > 1.1


def test_gold_faces_the_player_big_and_still_before_the_card_opens():
    opens = BEATS[Tier.GOLD].open
    still = [t / 100 for t in range(round(opens * 100))
             if abs(arrival(Tier.GOLD, t / 100).turn) < 3 and arrival(Tier.GOLD, t / 100).scale > 1.75]
    assert still[-1] - still[0] > 0.4


@pytest.mark.parametrize("tier", TIERS)
def test_values_stay_in_range_and_glow_breathes(tier):
    b = BEATS[tier]
    states = [toast_state(tier, i / 100) for i in range(-10, int(b.end * 100) + 50)]
    assert all(0 <= v <= 1 for s in states for v in astuple(s))
    held = [toast_state(tier, b.hit + 0.3 + i / 10).glow for i in range(20)]
    assert max(held) - min(held) > 0.1


@pytest.mark.parametrize("tier", TIERS)
def test_impact_lands_on_the_beat_and_fades(tier):
    hit = BEATS[tier].beat
    assert toast_state(tier, hit - 0.01).impact == 0
    assert 0 < toast_state(tier, hit + 0.2).impact < toast_state(tier, hit).impact / 2
    assert toast_state(tier, hit + 0.5).impact == 0


def test_higher_tiers_have_a_stronger_impact():
    assert [toast_state(t, BEATS[t].beat).impact for t in TIERS] == [0.5, 0.75, 1.0]


def test_gold_arrives_big_turning_and_lands_on_the_card():
    b = BEATS[Tier.GOLD]
    sizes = [arrival(Tier.GOLD, i / 100).scale for i in range(int(b.open * 100) + 1)]
    assert 1.75 <= max(sizes) <= 1.85
    landed = arrival(Tier.GOLD, b.open)
    assert landed.scale == pytest.approx(1) and landed.turn == pytest.approx(0)
    assert arrival(Tier.GOLD, 0.05).turn > 180


def test_edge_light_is_short_and_only_for_gold():
    hit = BEATS[Tier.GOLD].beat
    assert edge_light(Tier.GOLD, hit) == 1
    assert edge_light(Tier.GOLD, hit - 0.2) == 0 and edge_light(Tier.GOLD, hit + 0.8) == 0
    assert edge_light(Tier.BRONZE, BEATS[Tier.BRONZE].hit) == 0


@pytest.mark.parametrize("tier", TIERS)
def test_the_picture_stays_long_enough_to_click(tier):
    assert BEATS[tier].close - BEATS[tier].hit >= 10


def test_gold_explodes_in_size_exactly_on_the_beat():
    b = BEATS[Tier.GOLD]
    before = [arrival(Tier.GOLD, i / 100).scale for i in range(round(b.beat * 100) + 1)]
    assert max(before) < 0.8  # small until the beat
    assert arrival(Tier.GOLD, b.beat + 0.05).scale > 1.3  # most of it within three frames
    assert arrival(Tier.GOLD, b.beat + 0.12).scale == pytest.approx(1.8)
    assert arrival(Tier.GOLD, b.beat).turn == pytest.approx(0)  # already facing the player
    assert b.open - b.beat > 0.5  # the card waits for it


def test_bronze_and_silver_keep_the_beat_on_the_card():
    assert all(BEATS[t].beat == BEATS[t].hit for t in (Tier.BRONZE, Tier.SILVER))


def test_platinum_order():
    assert platinum_state(1.0).trophy < 1 and platinum_state(1.0).shards > 0
    at = platinum_state(1.8)
    assert at.flash == 1 and at.trophy == 1 and at.lines == (0, 0, 0)
    assert platinum_state(3.3).lines[0] == 1 and platinum_state(3.3).lines[1] == 0
    assert platinum_state(5.0).lines == (1, 1, 1) and platinum_state(5.0).flash == 0
    assert platinum_state(4.9).hint == 0 and platinum_state(600).hint == 1


def test_platinum_explodes_in_size_on_its_beat():
    assert platinum_state(1.8).scale < 0.5 < 1 < platinum_state(1.93).scale
    assert platinum_state(3.0).scale == pytest.approx(1)


def test_platinum_pulses_while_it_waits():
    assert platinum_state(4.9).pulse == 0
    cycle = [platinum_state(20 + i / 20).pulse for i in range(80)]  # one 4 s cycle
    assert max(cycle) > 0.9 and min(cycle) == 0


def test_journey_comes_after_the_words_piece_by_piece():
    assert journey_state(7.0).move == 0 and journey_state(7.0).stats == (0, 0, 0)
    first = journey_state(8.0)
    assert first.move == 1 and first.stats[0] > first.stats[1] and first.rarest == (0, 0, 0)
    done = journey_state(PLATINUM_TOLD)
    assert (done.stats, done.rarest, done.ends) == ((1, 1, 1), (1, 1, 1), 1)
