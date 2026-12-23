"""Turns numbers written as words ("sixty five", "அறுபத்தைந்து", "ஒன்றரை லட்சம்", "Class VIII") into digits."""
from __future__ import annotations

import re

T = "\u0b80-\u0bff"
_ONES = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9}
_TEENS = {"ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
          "eighteen": 18, "nineteen": 19}
_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
_ORDINALS = {"sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10, "eleventh": 11, "twelfth": 12}
_ROMAN = {"VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10, "XI": 11, "XII": 12}

_TA = {"பதினொன்று": 11, "பதினொரு": 11, "பன்னிரண்டு": 12, "பதிமூன்று": 13, "பதினான்கு": 14, "பதினைந்து": 15, "பதினாறு": 16, "பதினேழு": 17,
       "பதினெட்டு": 18, "பத்தொன்பது": 19, "இருபது": 20, "முப்பது": 30, "நாற்பது": 40, "ஐம்பது": 50, "அறுபது": 60, "எழுபது": 70, "எண்பது": 80,
       "தொண்ணூறு": 90}
_TA_STEM = {"இருபத்": 20, "முப்பத்": 30, "நாற்பத்": 40, "ஐம்பத்": 50, "அறுபத்": 60, "எழுபத்": 70, "எண்பத்": 80, "நாப்பத்": 40, "அம்பத்": 50, "எம்பத்": 80, "எழுவத்": 70, "அறுவத்": 60, "இருவத்": 20}
_TA_JOINED = {1: ("தொன்று", "தோரு", "தொண்ணு", "தி 1"), 2: ("தி 2", "திரெண்டு", "திரண்டு", "திரெண்டு"), 3: ("தி 3", "திமூணு", "துமூணு", "துமூன்று", "து மூன்று", "திமூன்று", "தி மூன்று"),
              4: ("தி 4", "துநான்கு", "திநாலு", "துநாலு", "து நான்கு", "திநான்கு", "தி நான்கு", "தி நாலு"), 5: ("தி 5", "தி அஞ்சு", "தைந்து", "தஞ்சு", "து ஐந்து", "தி ஐந்து"),
              6: ("தி 6", "தாறு", "து ஆறு", "தி ஆறு"), 7: ("தி 7", "தேழு", "து ஏழு", "தி ஏழு"), 8: ("தி 8", "தெட்டு", "து எட்டு", "தி எட்டு"),
              9: ("தி 9", "தொம்பது", "தொன்பது", "து ஒன்பது", "தி ஒன்பது")}
_TA |= {stem + end: tens + n for stem, tens in _TA_STEM.items() for n, ends in _TA_JOINED.items() for end in ends}
_TA_THOUSAND = {"பதினைந்தாயிர": 15, "பதினஞ்சாயிர": 15, "பத்தாயிர": 10, "இருபதாயிர": 20, "இருவதாயிர": 20, "முப்பதாயிர": 30, "நாற்பதாயிர": 40, "நாப்பதாயிர": 40, "ஐம்பதாயிர": 50, "அம்பதாயிர": 50,
                "அறுபதாயிர": 60, "அறுவதாயிர": 60, "எழுபதாயிர": 70, "எழுவதாயிர": 70, "எண்பதாயிர": 80, "எம்பதாயிர": 80, "தொண்ணூறாயிர": 90, "தொன்னூறாயிர": 90, "ஐயாயிர": 5, "அஞ்சாயிர": 5}
_TA_HALF = {"அரை": 0.5, "ஒன்றரை": 1.5, "இரண்டரை": 2.5, "மூன்றரை": 3.5, "நான்கரை": 4.5, "ஐந்தரை": 5.5}
_TA_CLASS = {"ஆறாம்": 6, "ஏழாம்": 7, "எட்டாம்": 8, "ஒன்பதாம்": 9, "பத்தாம்": 10, "பதினொன்றாம்": 11, "பதினோராம்": 11, "பன்னிரண்டாம்": 12}

_any = lambda d: "|".join(sorted(d, key=len, reverse=True))  # noqa: E731
_UNIT_EN = r"(?=[- ]*(?:lakhs?|crores?|thousand|acres?|hectares?|years?|months?|weeks?|days?|per ?cent|%|units|cents)\b)"
_UNIT_TA = r"(?=\s*(?:லட்ச|இலட்ச|ஆயிர|கோடி|ஏக்கர்|ஹெக்டேர்|சென்ட்|வய[தச]|வருட|ஆண்டு|மாத|வார|நாள்|நாட்க|சதவீத|சதவிகித|யூனிட்))"


def digits(t: str) -> str:
    half = {w: n + 0.5 for w, n in (_ONES | _TEENS).items()}
    t = re.sub(rf"(?<![{T}])({_any(_TA_THOUSAND)})[{T}]*", lambda m: str(_TA_THOUSAND[m[1]] * 1000), t)
    t = re.sub(rf"(?<![{T}\d])(?:(ஒன்றே|ஒண்ணே|இரண்டே|ரெண்டே|மூன்றே|மூணே) ?கால்|முக்கால்){_UNIT_TA}", lambda m: str({"ஒ": 1, "இ": 2, "ர": 2, "ம": 3}[m[1][0]] + 0.25) if m[1] else "0.75", t)
    t = re.sub(rf"\b({_any(half)}|\d) and a half\b", lambda m: str(half.get(m[1].lower(), 0) or float(m[1]) + 0.5), t, flags=re.I)
    t = re.sub(r"\ban? (acre|hectare|lakh) and a half\b", r"1.5 \1s", t, flags=re.I)
    t = re.sub(r"\ba couple of (?=acre|year|month|lakh)", "2 ", t, flags=re.I)
    t = re.sub(r"\bhalf an? (?=acre|lakh|hectare)", "0.5 ", t, flags=re.I)
    t = re.sub(rf"\b({_any(_TENS)})[- ]({_any(_ONES)})\b", lambda m: str(_TENS[m[1].lower()] + _ONES[m[2].lower()]), t, flags=re.I)
    plain = _TENS | _TEENS
    t = re.sub(rf"\b({_any(plain)})\b", lambda m: str(plain[m[1].lower()]), t, flags=re.I)
    t = re.sub(rf"(?:(?<=\bis )|(?<=\bam )|(?<=ged ))({_any(_ONES)})(?= *(?:[,.;?!]|$|and\b|now\b))", lambda m: str(_ONES[m[1].lower()]), t, flags=re.I)
    t = re.sub(rf"\b({_any(_ONES)})\b{_UNIT_EN}", lambda m: str(_ONES[m[1].lower()]), t, flags=re.I)
    t = re.sub(rf"\b({_any(_ORDINALS)}) (?=class|std|standard|grade)", lambda m: f"{_ORDINALS[m[1].lower()]}th ", t, flags=re.I)
    t = re.sub(r"\b((?i:class|classes|std|standard)) (VIII|VII|VI|IX|XII|XI|X)\b", lambda m: f"{m[1]} {_ROMAN[m[2]]}", t)
    t = re.sub(rf"(?<![{T}])({_any(_TA_CLASS)})\s*(?=வகுப்)", lambda m: f"{_TA_CLASS[m[1]]}-ம் ", t)
    t = re.sub(rf"(?<![{T}])({_any(_TA_HALF)}){_UNIT_TA}", lambda m: str(_TA_HALF[m[1]]), t)
    return re.sub(rf"(?<![{T}])({_any(_TA)})(?![{T}])", lambda m: str(_TA[m[1]]), t)
