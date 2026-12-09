from datetime import datetime

from guide2achieve import strings
from guide2achieve.core.panel_model import format_unlock_date
from guide2achieve.core.tiers import Tier, format_percent
from guide2achieve.locales import en, pt_br


def _keys(module) -> set[str]:
    return {k for k in vars(module) if k.isupper()}


def test_english_is_the_default():
    assert strings.DEFAULT_LANGUAGE == "en"
    assert strings.language() == "en"
    assert strings.TROPHY_HEADLINE == "You earned a trophy"


def test_both_languages_define_the_same_texts():
    assert _keys(en) == _keys(pt_br)


def test_switch_to_portuguese_and_back():
    assert strings.set_language("pt-BR") == "pt-BR"
    assert Tier.GOLD.label == "Ouro"
    assert format_percent(12.4) == "12,4%"
    ts = int(datetime(2026, 11, 11, 12).timestamp())
    assert format_unlock_date(ts) == "Obtida em 11/11/2026"
    strings.set_language("en")
    assert Tier.GOLD.label == "Gold"
    assert format_percent(12.4) == "12.4%"
    assert format_unlock_date(ts) == "Unlocked on 2026-11-11"


def test_unknown_language_falls_back_to_english():
    assert strings.set_language("xx") == "en"
    assert strings.language() == "en"


def test_decimal_uses_the_active_separator():
    assert strings.decimal("0,5–1%") == "0.5–1%"
    strings.set_language("pt-BR")
    assert strings.decimal("0.5–1%") == "0,5–1%"
