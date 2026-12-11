"""Progress toward countable achievements ("kill 100 enemies" -> 37/100).

Sources, in order: the link Steam publishes in the local schema, a curated map shipped with
the app, and a count the player keeps by hand. Only pending achievements get progress.
"""

from __future__ import annotations

import json
import math
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from guide2achieve import strings
from guide2achieve.services.http import atomic_write
from guide2achieve.steam.schema import AchievementDef, StatDef

Source = Literal["steam", "mapped", "manual", "unknown"]  # unknown: target from the description, no count


@dataclass(frozen=True)
class Progress:
    current: int
    target: int | None
    source: Source
    # the target came from the description: at 0 the count goes back to "?/target"
    from_desc: bool = field(default=False, compare=False)

    def text(self) -> str:
        if self.source == "unknown":
            return f"?/{format_count(self.target or 0)}"
        if not self.target:
            return format_count(self.current)
        return f"{format_count(self.current)}/{format_count(self.target)}"

    def fraction(self) -> float | None:
        if self.source == "unknown" or not self.target:
            return None
        return min(1.0, self.current / self.target)


_SUPER = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


def _power(n: int) -> str:
    """`10²⁸`, `1.5 × 10¹⁸`: every significant digit is kept."""
    if n.bit_length() > 13_000:  # past Python's int→str limit: the exponent is enough
        return "10" + str(int(math.log10(n))).translate(_SUPER)
    digits = str(n)
    exp = str(len(digits) - 1).translate(_SUPER)
    sig = digits.rstrip("0")
    if sig == "1":
        return f"10{exp}"
    mant = sig[0] + (strings.DECIMAL_SEP + sig[1:] if len(sig) > 1 else "")
    return f"{mant} × 10{exp}"


def format_count(n: int) -> str:
    """`1,500`; from a million on, the scale's name and the power (`100 trillion (10¹⁴)`)."""
    if n < 10**6:
        return f"{n:,}".replace(",", strings.THOUSANDS_SEP)
    names = strings.SCALES + strings.LARGE_SCALES  # (singular, plural) from 10^6, every 10^3
    if n.bit_length() > 13_000:
        return _power(n)
    i = (len(str(n)) - 7) // 3
    if i >= len(names):
        return _power(n)  # past every name the language has
    unit = 10 ** (6 + 3 * i)
    whole, rest = divmod(n, unit)
    num = f"{whole:,}".replace(",", strings.THOUSANDS_SEP)
    frac = str(rest).zfill(len(str(unit)) - 1).rstrip("0") if rest else ""
    if frac:
        num += strings.DECIMAL_SEP + frac
    singular, plural = names[i]
    name = singular if whole == 1 else plural  # "1,5 milhão": singular below 2
    return f"{num} {name} ({_power(n)})"


# digits, with thousands separators of any language (1,000 / 1.000 / 1 000)
_DIGITS = re.compile(r"(?<!\d)(\d{1,3}(?:[,.\u00a0\u202f ]\d{3})+|\d+)(?!\d)")
_WORD = re.compile(r"[^\W\d_]+")
_SMALL = {
    "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
    "dois": 2, "duas": 2, "três": 3, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6, "sete": 7, "oito": 8,
    "nove": 9, "dez": 10, "onze": 11, "doze": 12, "treze": 13, "catorze": 14, "quatorze": 14, "quinze": 15,
    "dezesseis": 16, "dezasseis": 16, "dezessete": 17, "dezoito": 18, "dezenove": 19, "vinte": 20,
    "trinta": 30, "quarenta": 40, "cinquenta": 50, "sessenta": 60, "setenta": 70, "oitenta": 80,
    "noventa": 90, "cem": 100,
}
_SCALES = {
    "hundred": 100, "thousand": 1_000, "million": 1_000_000, "billion": 1_000_000_000,
    "trillion": 1_000_000_000_000, "mil": 1_000, "milhão": 1_000_000, "milhao": 1_000_000,
    "milhões": 1_000_000, "milhoes": 1_000_000, "bilhão": 1_000_000_000, "bilhao": 1_000_000_000,
    "bilhões": 1_000_000_000, "bilhoes": 1_000_000_000, "trilhão": 1_000_000_000_000,
    "trilhao": 1_000_000_000_000, "trilhões": 1_000_000_000_000, "trilhoes": 1_000_000_000_000,
}
_UNITS = ("", "un", "duo", "tre", "quattuor", "quin", "sex", "septen", "octo", "novem")
_TENS = ("", "dec", "vigint", "trigint", "quadragint", "quinquagint", "sexagint", "septuagint", "octogint",
         "nonagint")
# short scale from 10^15 (n = 5) to 10^303 (centillion): 10^(3n + 3)
_LARGE_EN = ["quadrillion", "quintillion", "sextillion", "septillion", "octillion", "nonillion"] + [
    _UNITS[n % 10] + _TENS[n // 10] + "illion" for n in range(10, 100)] + ["centillion"]
_LARGE_PT = ("quatril quintil sextil septil octil nonil decil undecil duodecil tredecil quatuordecil "
             "quindecil sexdecil septendecil octodecil novendecil vigintil").split()
for _i, _en in enumerate(_LARGE_EN):
    _SCALES[_en] = 10 ** (15 + 3 * _i)
for _i, _pt in enumerate(_LARGE_PT):
    for _w in (_pt + "hão", _pt + "hões", _pt + "hao", _pt + "hoes"):
        _SCALES[_w] = 10 ** (15 + 3 * _i)
_SCALES.update({"setilhão": 10**24, "setilhões": 10**24})
_SCALE_AFTER = re.compile(r"()((?:\s+[^\W\d_]+)+)")
_ONE = {"one", "um", "uma"}  # only as a multiplier ("one million"): alone it is rarely a target


_HUNDREDS = {"cento": 100, "duzentos": 200, "duzentas": 200, "trezentos": 300, "trezentas": 300,
             "quatrocentos": 400, "quatrocentas": 400, "quinhentos": 500, "quinhentas": 500,
             "seiscentos": 600, "seiscentas": 600, "setecentos": 700, "setecentas": 700,
             "oitocentos": 800, "oitocentas": 800, "novecentos": 900, "novecentas": 900}
_AND = {"and", "e"}
_PLURAL_SCALE = re.compile(r"(?:s|ões|oes)$")


def _word_phrase(words: list[str], i: int) -> tuple[int, int] | None:
    """The spelled-out number starting at words[i] and the index of its last word."""
    total = current = 0
    parts: list[str] = []
    k = last = i
    while k < len(words):
        w = words[k]
        if w in _AND and parts and k + 1 < len(words) and (
                words[k + 1] in _SMALL or words[k + 1] in _HUNDREDS or words[k + 1] in _ONE):
            k += 1
            continue
        if w in _SMALL or w in _HUNDREDS:
            current += _SMALL.get(w) or _HUNDREDS[w]
        elif w in _ONE:
            current += 1
        elif w == "hundred":
            current = max(current, 1) * 100
        elif w in _SCALES:
            total += max(current, 1) * _SCALES[w]
            current = 0
        else:
            break
        parts.append(w)
        last = k
        k += 1
    if not parts:
        return None
    if len(parts) == 1 and parts[0] in _ONE:
        return None  # "in one tree": a lone "one" is not a target
    if len(parts) == 1 and parts[0] in _SCALES and parts[0] != "hundred" and _PLURAL_SCALE.search(parts[0]):
        return None  # "milhões de moedas", "thousands of": no amount
    value = total + current
    return (value, last) if value else None


def _first_word_number(text: str) -> tuple[int, int, int] | None:
    found = list(_WORD.finditer(text))
    words = [m.group().lower() for m in found]
    for i, w in enumerate(words):
        if w in _SMALL or w in _HUNDREDS or w in _ONE or w in _SCALES:
            hit = _word_phrase(words, i)
            if hit:
                return found[i].start(), found[hit[1]].end(), hit[0]
    return None


_SUFFIX = {"k": 1_000, "K": 1_000, "M": 1_000_000}
_TIME_OR_ORDINAL = re.compile(r"(?::\d|%|º|ª|°|(?:st|nd|rd|th)\b)", re.IGNORECASE)
_DECIMAL = re.compile(r"[.,](\d+)")
_MAX_DECIMALS = 6


def _with_scale(value: int, after: str, frac: str = "") -> tuple[int, int]:
    """`10 octillion`, `1.5 million`: the value and how many characters of `after` the scale words take."""
    m = _SCALE_AFTER.match(after)
    if not m:
        return value, 0
    scale, used = 1, 0
    for w in re.finditer(r"\s+([^\W\d_]+)", after):
        if w.start() != used or w.group(1).lower() not in _SCALES:
            break
        scale *= _SCALES[w.group(1).lower()]
        used = w.end()
    if scale == 1:
        return value, 0
    return (value * 10 ** len(frac) + int(frac or 0)) * scale // 10 ** len(frac), used


def _digit_target(text: str, m: re.Match) -> tuple[int, int] | None:
    """The value of a digit run and where it ends, or None when it isn't an amount (C4, 1st, 1:30, 1.5x, 100%)."""
    raw = re.sub(r"\D", "", m.group())
    if len(raw) > 300:
        return None
    before = text[m.start() - 1] if m.start() else " "
    if before.isalnum() or before in "-:/._":
        return None
    value, end = int(raw), m.end()
    rest = text[end:]
    frac = ""
    d = _DECIMAL.match(rest)
    if d:  # 1.5 million / 2.5k: a decimal only counts in front of a scale
        if len(d.group(1)) > _MAX_DECIMALS:
            return None
        frac, rest, end = d.group(1), rest[d.end():], end + d.end()
    if rest[:1] in _SUFFIX and not rest[1:2].isalnum():
        mult = _SUFFIX[rest[0]]
        return (value * 10 ** len(frac) + int(frac or 0)) * mult // 10 ** len(frac), end + 1
    if _TIME_OR_ORDINAL.match(rest) or rest[:1].isalnum() or (rest[:1] in "-–" and rest[1:2].isdigit()):
        return None
    scaled, used = _with_scale(value, rest, frac)
    if frac and not used:
        return None  # 1.5x, Patch 1.0, 1.5 coins
    return scaled, end + used


def target_match(text: str) -> tuple[int, int, int] | None:
    """(start, end, value) of the first amount in a description: digits or spelled out, English or Portuguese."""
    text = text or ""
    found: list[tuple[int, int, int]] = []
    for m in _DIGITS.finditer(text):
        try:
            hit = _digit_target(text, m)
        except ValueError:  # a number too long for int(): not an amount anyone counts
            hit = None
        if hit and hit[0]:
            found.append((m.start(), hit[1], hit[0]))
            break
    word = _first_word_number(text)
    if word:
        found.append(word)
    return min(found) if found else None


def target_from_text(text: str) -> int | None:
    """The first amount in an achievement's description."""
    hit = target_match(text)
    return hit[2] if hit else None


def highlight_parts(text: str) -> list[tuple[str, bool]]:
    """The description split so the amount can be drawn in bold: [(text, is_amount), …]."""
    if not text:
        return []
    hit = target_match(text)
    if hit is None:
        return [(text, False)]
    start, end, _ = hit
    return [(t, b) for t, b in ((text[:start], False), (text[start:end], True), (text[end:], False)) if t]


def unknown_progress(desc: str) -> Progress | None:
    """`?/target` for an achievement whose progress can't be tracked.

    Hidden achievements get it too: the UI keeps their description concealed, and the counter is a clue.
    """
    target = target_from_text(desc)
    return Progress(0, target, "unknown", from_desc=True) if target else None


MANUAL_LIMIT = 100  # a target from the description above this is not counted by hand (1 decillion cookies…)


def can_count_by_hand(prog: Progress | None) -> bool:
    """No counter yet, the player's own count, or `?/target` small enough to count with +1."""
    if prog is None or prog.source == "manual":
        return True
    return prog.source == "unknown" and (prog.target or 0) <= MANUAL_LIMIT


def progress_tip(prog: Progress | None, can_count: bool = False) -> str:
    """Why a counter shows `?`; `can_count`: the view offers −1/+1 (only the in-game panel does)."""
    if prog is None or prog.source != "unknown":
        return ""
    if can_count and can_count_by_hand(prog):
        return strings.PROGRESS_UNKNOWN_HELP
    return strings.PROGRESS_UNKNOWN_HELP_NOCOUNT


@dataclass(frozen=True)
class MapEntry:
    stat: str | None
    target: int


def default_map_path() -> Path:
    return Path(__file__).resolve().parent.parent / "assets" / "progress_map.json"


def load_progress_map(path: Path) -> dict[int, dict[str, MapEntry]]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    out: dict[int, dict[str, MapEntry]] = {}
    for appid, entries in raw.items() if isinstance(raw, dict) else ():
        if str(appid).startswith("_") or not str(appid).isdigit() or not isinstance(entries, dict):
            continue
        game: dict[str, MapEntry] = {}
        for api, e in entries.items():
            if not isinstance(e, dict) or isinstance(e.get("target"), bool) or not isinstance(e.get("target"), int):
                continue
            stat = e.get("stat")
            game[str(api)] = MapEntry(str(stat) if stat else None, e["target"])
        if game:
            out[int(appid)] = game
    return out


class ManualProgress:
    """Counts the player keeps by hand, saved as {"<appid>": {"<api_name>": n}}."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._lock = threading.RLock()  # the panel's loader thread clears counts while the UI thread steps them
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raw = {}
        self._data: dict[str, dict[str, int]] = {}
        for appid, counts in raw.items() if isinstance(raw, dict) else ():
            if isinstance(counts, dict):
                self._data[str(appid)] = {str(k): v for k, v in counts.items()
                                          if isinstance(v, int) and not isinstance(v, bool) and v > 0}

    def get(self, appid: int, api_name: str) -> int:
        with self._lock:
            return self._data.get(str(appid), {}).get(api_name, 0)

    def for_app(self, appid: int) -> dict[str, int]:
        with self._lock:
            return dict(self._data.get(str(appid), {}))

    def step(self, appid: int, api_name: str, delta: int, limit: int | None = None) -> int:
        """Adds `delta` (never below 0 nor above `limit`) and returns the new count."""
        with self._lock:
            value = max(0, self.get(appid, api_name) + delta)
            if limit is not None:
                value = min(value, limit)
            game = self._data.setdefault(str(appid), {})
            if value:
                game[api_name] = value
            else:
                game.pop(api_name, None)
            self._save()
            return value

    def clear(self, appid: int, api_name: str) -> None:
        with self._lock:
            if api_name in self._data.get(str(appid), {}):
                self._data[str(appid)].pop(api_name)
                self._save()

    def _save(self) -> None:
        """Writes under the lock; a failed write (file locked by antivirus…) keeps the count in memory."""
        data = {k: dict(v) for k, v in self._data.items() if v}
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            atomic_write(self._path, json.dumps(data, indent=2, sort_keys=True).encode("utf-8"))
        except OSError:
            pass


def _clamp(value: float, low: float, high: float) -> int:
    return round(min(max(value, low), high))


def resolve_progress(defs: list[AchievementDef], stat_defs: dict[str, StatDef], values: dict[int, float],
                     unlocks: dict[tuple[int, int], int], mapping: dict[str, MapEntry],
                     manual: dict[str, int], descs: dict[str, str] | None = None,
                     hidden: set[str] | None = None) -> dict[str, Progress]:
    descs = descs or {}  # `hidden` is accepted for callers' clarity; hidden achievements show counters too
    out: dict[str, Progress] = {}
    for d in defs:
        if (d.stat_id, d.bit) in unlocks:
            continue
        link = d.progress
        if link is not None and link.stat_name in stat_defs:
            stat = stat_defs[link.stat_name]
            current = _clamp(values.get(stat.stat_id, stat.default), link.min_val, link.max_val)
            out[d.api_name] = Progress(current, round(link.max_val), "steam")
            continue
        entry = mapping.get(d.api_name)
        if entry is not None and entry.stat and entry.stat in stat_defs:
            stat = stat_defs[entry.stat]
            out[d.api_name] = Progress(_clamp(values.get(stat.stat_id, stat.default), 0, entry.target),
                                       entry.target, "mapped")
            continue
        count = manual.get(d.api_name, 0)
        if entry is None and count and (target_from_text(descs.get(d.api_name, "")) or 0) > MANUAL_LIMIT:
            count = 0  # a count kept before the limit existed: the target is too large to count by hand
        if entry is not None or count:
            target = entry.target if entry else target_from_text(descs.get(d.api_name, ""))
            out[d.api_name] = Progress(count, target, "manual", from_desc=entry is None and target is not None)
            continue
        unknown = unknown_progress(descs.get(d.api_name, ""))
        if unknown is not None:
            out[d.api_name] = unknown
    return out
