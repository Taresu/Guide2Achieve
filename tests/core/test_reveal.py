from dataclasses import astuple

import pytest

from guide2achieve.core.reveal import BEATS, Beats, arrival, blast, border_light, charge, fire, push, toast_state
from guide2achieve.core.tiers import Tier

TIERS = (Tier.BRONZE, Tier.SILVER, Tier.GOLD)


def test_beats_match_the_design():
    assert BEATS[Tier.BRONZE] == Beats(0.5, 0.8, 3.0, 3.5, 4.3)
    assert BEATS[Tier.SILVER] == Beats(0.6, 0.9, 3.5, 4.2, 5.1)
    assert BEATS[Tier.GOLD] == Beats(0.8, 1.1, 4.0, 5.0, 6.1)


@pytest.mark.parametrize("tier", TIERS)
def test_reveal_order(tier):
    b = BEATS[tier]
    start, opening = toast_state(tier, 0), toast_state(tier, b.open)
    assert start.trophy == 0 and start.box == 0
    assert opening.trophy == 1 and opening.entrance == 1 and opening.box == 0 and opening.text == 0
    assert toast_state(tier, b.hit).box == 1  # fully open exactly on the second hit
    assert toast_state(tier, b.hit).text == 0
    held = toast_state(tier, b.charge)
    assert (held.box, held.text, held.icon, held.trophy) == (1, 1, 1, 0)
    last = toast_state(tier, b.burst + 0.4)  # box gone, trophy back for the last shine
    assert last.box == 0 and last.trophy == 1 and last.icon == 0
    assert toast_state(tier, b.end).trophy == 0


@pytest.mark.parametrize("tier", TIERS)
def test_values_stay_in_range_and_glow_breathes(tier):
    b = BEATS[tier]
    states = [toast_state(tier, i / 100) for i in range(-10, int(b.end * 100) + 50)]
    assert all(0 <= v <= 1 for s in states for v in astuple(s))
    held = [toast_state(tier, b.hit + 0.3 + i / 10).glow for i in range(20)]
    assert max(held) - min(held) > 0.1


@pytest.mark.parametrize("tier", TIERS)
def test_impact_lands_on_the_second_hit_and_fades(tier):
    hit = BEATS[tier].hit
    assert toast_state(tier, hit - 0.01).impact == 0
    assert 0 < toast_state(tier, hit + 0.2).impact < toast_state(tier, hit).impact / 2
    assert toast_state(tier, hit + 0.5).impact == 0


def test_higher_tiers_have_a_stronger_impact():
    assert [toast_state(t, BEATS[t].hit).impact for t in TIERS] == [0.5, 0.75, 1.0]


@pytest.mark.parametrize("tier, size", ((Tier.BRONZE, 1.2), (Tier.SILVER, 1.4), (Tier.GOLD, 1.8)))
def test_trophy_arrives_big_turning_and_lands_on_the_card(tier, size):
    b = BEATS[tier]
    assert max(arrival(tier, i / 100).scale for i in range(int(b.open * 100) + 1)) == pytest.approx(size, abs=0.05)
    landed = arrival(tier, b.open)
    assert landed.scale == pytest.approx(1) and landed.turn == pytest.approx(0)
    assert arrival(tier, 0.02).turn > 180


def test_fire_grows_with_the_tier_and_with_the_charge():
    calm = [fire(t, BEATS[t].hit + 1) for t in TIERS]
    assert 0 < calm[0] < calm[1] < calm[2]
    b = BEATS[Tier.GOLD]
    assert fire(Tier.GOLD, b.burst - 0.01) > 2 * fire(Tier.GOLD, b.charge)
    assert all(fire(t, 0) == 0 and fire(t, BEATS[t].end) == 0 for t in TIERS)


@pytest.mark.parametrize("tier", TIERS)
def test_border_light_pulses_with_the_card_and_peaks_on_the_burst(tier):
    b = BEATS[tier]
    peak = border_light(tier, b.burst)
    assert border_light(tier, b.hit - 0.2) == 0 and border_light(tier, b.end) == 0
    assert 0 < border_light(tier, b.hit) < peak
    assert border_light(tier, b.charge + 0.1) < border_light(tier, b.burst - 0.05) < peak


def test_border_light_grows_with_the_tier():
    assert [border_light(t, BEATS[t].burst) for t in TIERS] == [0.35, 0.6, 1.0]


@pytest.mark.parametrize("tier", TIERS)
def test_card_stays_whole_while_it_charges_then_bursts(tier):
    b = BEATS[tier]
    levels = [charge(tier, b.charge + (b.burst - b.charge) * i / 10) for i in range(10)]
    assert levels[0] == 0 and levels == sorted(levels) and levels[-1] > 0
    just_before = toast_state(tier, b.burst - 0.001)
    assert (just_before.box, just_before.text, just_before.icon) == (1, 1, 1)
    after = toast_state(tier, b.burst)
    assert (after.box, after.text, after.icon, after.trophy) == (0, 0, 0, 1)
    assert charge(tier, b.burst) == 0
    assert blast(tier, b.burst - 0.01) == 0 and 0 < blast(tier, b.burst + 0.1) < 1


def test_higher_tiers_charge_harder():
    peaks = [charge(t, BEATS[t].burst - 0.001) for t in TIERS]
    assert peaks[0] < peaks[1] < peaks[2]


@pytest.mark.parametrize("tier", TIERS)
def test_push_kicks_on_both_impacts_and_settles(tier):
    b = BEATS[tier]
    assert push(tier, b.hit - 0.01) == 0
    assert 0 < push(tier, b.hit) < push(tier, b.burst)
    assert push(tier, b.charge) == 0


def test_border_stays_alive_while_the_card_is_up():
    b = BEATS[Tier.GOLD]
    assert 0.1 < border_light(Tier.GOLD, (b.hit + b.charge) / 2) < 0.4
