"""Tamil numbers as words, in the spoken style our training labels use (owner decision 2026-11-27).

The labels mostly use the spoken linking form with -த்தி (இருபத்தி ஒன்று, ஆயிரத்தி ஐந்நூறு), so that
is what this writes. Used to (1) score digit references fairly against a model that writes words,
and (2) keep digit clips in training instead of dropping them.

Handles integers (with Indian or Western comma grouping) and simple decimals (2.5 -> இரண்டு புள்ளி
ஐந்து). Anything it can't read is left as is.
"""

from __future__ import annotations

import re

UNITS = ["பூஜ்யம்", "ஒன்று", "இரண்டு", "மூன்று", "நான்கு", "ஐந்து", "ஆறு", "ஏழு", "எட்டு", "ஒன்பது"]
TEENS = ["பத்து", "பதினொன்று", "பன்னிரண்டு", "பதிமூன்று", "பதினான்கு", "பதினைந்து", "பதினாறு",
         "பதினேழு", "பதினெட்டு", "பத்தொன்பது"]
# tens: (whole word, linking form before a unit)
TENS = {2: ("இருபது", "இருபத்தி"), 3: ("முப்பது", "முப்பத்தி"), 4: ("நாற்பது", "நாற்பத்தி"),
        5: ("ஐம்பது", "ஐம்பத்தி"), 6: ("அறுபது", "அறுபத்தி"), 7: ("எழுபது", "எழுபத்தி"),
        8: ("எண்பது", "எண்பத்தி"), 9: ("தொண்ணூறு", "தொண்ணூற்றி")}
# hundreds: (whole word, linking form)
HUNDREDS = {1: ("நூறு", "நூற்றி"), 2: ("இருநூறு", "இருநூற்றி"), 3: ("முந்நூறு", "முந்நூற்றி"),
            4: ("நானூறு", "நானூற்றி"), 5: ("ஐந்நூறு", "ஐந்நூற்றி"), 6: ("அறுநூறு", "அறுநூற்றி"),
            7: ("எழுநூறு", "எழுநூற்றி"), 8: ("எண்ணூறு", "எண்ணூற்றி"),
            9: ("தொள்ளாயிரம்", "தொள்ளாயிரத்தி")}
# 1000 x n for n < 10: (whole word, linking form)
THOUSANDS = {1: ("ஆயிரம்", "ஆயிரத்தி"), 2: ("இரண்டாயிரம்", "இரண்டாயிரத்தி"),
             3: ("மூவாயிரம்", "மூவாயிரத்தி"), 4: ("நான்காயிரம்", "நான்காயிரத்தி"),
             5: ("ஐயாயிரம்", "ஐயாயிரத்தி"), 6: ("ஆறாயிரம்", "ஆறாயிரத்தி"),
             7: ("ஏழாயிரம்", "ஏழாயிரத்தி"), 8: ("எட்டாயிரம்", "எட்டாயிரத்தி"),
             9: ("ஒன்பதாயிரம்", "ஒன்பதாயிரத்தி")}


def _below_100(n: int) -> str:
    if n < 10:
        return UNITS[n]
    if n < 20:
        return TEENS[n - 10]
    t, u = divmod(n, 10)
    whole, link = TENS[t]
    return whole if u == 0 else f"{link} {UNITS[u]}"


def _below_1000(n: int) -> str:
    h, rest = divmod(n, 100)
    if h == 0:
        return _below_100(rest)
    whole, link = HUNDREDS[h]
    return whole if rest == 0 else f"{link} {_below_100(rest)}"


def _scaled(n: int, whole: str, link: str, rest: int) -> str:
    """n lakh / n crore style: '<n> இலட்சம்', or '<n> இலட்சத்தி <rest>'."""
    head = "ஒரு" if n == 1 else _to_words(n)
    return f"{head} {whole}" if rest == 0 else f"{head} {link} {_to_words(rest)}"


def _to_words(n: int) -> str:
    if n < 1000:
        return _below_1000(n)
    if n < 100_000:
        k, rest = divmod(n, 1000)
        if k < 10:
            whole, link = THOUSANDS[k]
        else:  # 10,000 to 99,999: பத்தாயிரம், இருபதாயிரம், இருபத்தி ஐந்தாயிரம்
            t, u = divmod(k, 10)
            if k >= 20 and u:
                whole = f"{TENS[t][1]} {THOUSANDS[u][0]}"
            else:
                w = _below_100(k)
                whole = w[:-1] + "ாயிரம்" if w.endswith("ு") else f"{w} ஆயிரம்"
            link = whole[:-2] + "த்தி"
        return whole if rest == 0 else f"{link} {_below_1000(rest)}"
    if n < 10_000_000:
        lakh, rest = divmod(n, 100_000)
        return _scaled(lakh, "இலட்சம்", "இலட்சத்தி", rest)
    crore, rest = divmod(n, 10_000_000)
    return _scaled(crore, "கோடி", "கோடியே", rest)


def number_to_words(n: int) -> str:
    """Non-negative integer to spoken-style Tamil words."""
    if n < 0:
        raise ValueError("negative numbers are not supported")
    return _to_words(n)


# 1,23,456 / 123,456 / 2024 / 3.14 ; a comma group must be 2 or 3 digits so '1,2' stays a list.
_NUMBER = re.compile(r"\d+(?:,\d{2,3})*(?:\.\d+)?")


def _spell(match: re.Match[str]) -> str:
    token = match.group(0)
    whole, _, frac = token.partition(".")
    words = number_to_words(int(whole.replace(",", "")))
    if frac:
        words += " புள்ளி " + " ".join(UNITS[int(d)] for d in frac)
    return f" {words} "


def digits_to_words(text: str) -> str:
    """Replace every number in a Tamil sentence with spoken-style Tamil words."""
    if not any(ch.isdigit() for ch in text):
        return text
    # ASCII digits only; Tamil digits (௧...) are rare in our data and left for the normalizer.
    out = _NUMBER.sub(lambda m: _spell(m) if m.group(0).isascii() else m.group(0), text)
    return re.sub(r"\s+", " ", out).strip()
