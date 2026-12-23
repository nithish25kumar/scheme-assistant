"""Tokenising for the keyword search, in English and Tamil."""
import re
import unicodedata

_WORD = re.compile(r"[a-z0-9]+|[\u0b80-\u0bff]+")
_STOP = set("a an the is are was were be been do does did will can could i my me we our you your he she it its of for to in on at by from "
            "with and or if any there this that what which how much many get give gives given under as not no have has had about would should".split())
_STOP_TA = set("எனக்கு என் நான் நாங்கள் எங்கள் உள்ளது உள்ள என்ன எவ்வளவு எப்படி எந்த யார் ஒரு இந்த அந்த கிடைக்குமா கிடைக்கும் வேண்டும் முடியுமா "
               "திட்டம் திட்டத்தில் திட்டத்துக்கு உண்டா மற்றும் அல்லது".split())


def tokens(text: str) -> list[str]:
    text = unicodedata.normalize("NFC", text).lower().replace(",", "")
    out = []
    for w in _WORD.findall(text):
        if w in _STOP or w in _STOP_TA:
            continue
        if w[0] >= "\u0b80":
            # Tamil adds case endings to the word, so index a stem-like prefix as well.
            out.append(w)
            if len(w) > 6:
                out.append(w[:6] + "*")
        else:
            out.append(w[:-1] if len(w) > 3 and w.endswith("s") else w)
    return out
