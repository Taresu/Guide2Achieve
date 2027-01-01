from dataclasses import astuple

import pytest

from guide2achieve.core.reveal import BEATS, ROLL, Beats, arrival, edge_light, shake, toast_state
from guide2achieve.core.tiers import Tier

TIERS = (Tier.BRONZE, Tier.SILVER, Tier.GOLD)


def test_beats_match_the_design():
    assert BEATS[Tier.BRONZE] == Beats(1.1, 1.4, 6.4, 8.2)
    assert BEATS[Tier.SILVER] == Beats(1.3, 1.6, 6.8, 8.7)
    assert BEATS[Tier.GOLD] == Beats(1.7, 2.0, 7.5, 10.2)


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
def test_impact_lands_on_the_second_hit_and_fades(tier):
    hit = BEATS[tier].hit
    assert toast_state(tier, hit - 0.01).impact == 0
    assert 0 < toast_state(tier, hit + 0.2).impact < toast_state(tier, hit).impact / 2
    assert toast_state(tier, hit + 0.5).impact == 0


def test_higher_tiers_have_a_stronger_impact():
    assert [toast_state(t, BEATS[t].hit).impact for t in TIERS] == [0.5, 0.75, 1.0]


def test_gold_arrives_big_turning_and_lands_on_the_card():
    b = BEATS[Tier.GOLD]
    sizes = [arrival(Tier.GOLD, i / 100).scale for i in range(int(b.open * 100) + 1)]
    assert 1.75 <= max(sizes) <= 1.85
    landed = arrival(Tier.GOLD, b.open)
    assert landed.scale == pytest.approx(1) and landed.turn == pytest.approx(0)
    assert arrival(Tier.GOLD, 0.05).turn > 180


def test_edge_light_is_short_and_only_for_gold():
    hit = BEATS[Tier.GOLD].hit
    assert edge_light(Tier.GOLD, hit) == 1
    assert edge_light(Tier.GOLD, hit - 0.2) == 0 and edge_light(Tier.GOLD, hit + 0.8) == 0
    assert edge_light(Tier.BRONZE, BEATS[Tier.BRONZE].hit) == 0


def test_side_flash_bursts_again_as_the_gold_trophy_leaves():
    b = BEATS[Tier.GOLD]
    assert edge_light(Tier.GOLD, b.close) == 0 and edge_light(Tier.GOLD, b.burst) == 1
    assert edge_light(Tier.GOLD, b.end) == 0
    back = toast_state(Tier.GOLD, b.burst)
    assert (back.box, back.trophy, back.impact) == (0, 1, 1)
    assert toast_state(Tier.BRONZE, BEATS[Tier.BRONZE].burst).impact == 0  # only gold ends with a burst


@pytest.mark.parametrize("tier", TIERS)
def test_the_picture_stays_long_enough_to_click(tier):
    assert BEATS[tier].close - BEATS[tier].hit >= 5


def test_gold_rolls_only_after_the_card_is_gone_and_bursts_at_the_very_end():
    b = BEATS[Tier.GOLD]
    assert toast_state(Tier.GOLD, b.burst - ROLL).box == 0
    assert b.end - b.burst < 1


def test_gold_shakes_on_the_last_blow_and_settles_before_leaving():
    b = BEATS[Tier.GOLD]
    def reach(start, end):
        return max(abs(v) for i in range(21) for v in shake(Tier.GOLD, start + (end - start) * i / 20))
    assert shake(Tier.GOLD, b.burst - 0.01) == (0, 0) and shake(Tier.GOLD, b.hit) == (0, 0)
    assert reach(b.burst, b.burst + 0.15) > 6 > 2 > reach(b.burst + 0.4, b.burst + 0.6)
    assert shake(Tier.GOLD, b.end) == (0, 0)
    assert shake(Tier.BRONZE, BEATS[Tier.BRONZE].burst + 0.1) == (0, 0)
