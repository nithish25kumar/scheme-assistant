"""Writes a Tamil sentence the way it is said: numbers, amounts, dates, short forms and web addresses in Tamil words."""
from __future__ import annotations

import re

T = "\u0b80-\u0bff"
_ONES = ["பூஜ்ஜியம்", "ஒன்று", "இரண்டு", "மூன்று", "நான்கு", "ஐந்து", "ஆறு", "ஏழு", "எட்டு", "ஒன்பது", "பத்து", "பதினொன்று", "பன்னிரண்டு", "பதிமூன்று",
         "பதினான்கு", "பதினைந்து", "பதினாறு", "பதினேழு", "பதினெட்டு", "பத்தொன்பது"]
_TENS = {2: "இருபது", 3: "முப்பது", 4: "நாற்பது", 5: "ஐம்பது", 6: "அறுபது", 7: "எழுபது", 8: "எண்பது", 9: "தொண்ணூறு"}
_JOINED = {1: "தொன்று", 2: "திரண்டு", 3: "து மூன்று", 4: "து நான்கு", 5: "தைந்து", 6: "தாறு", 7: "தேழு", 8: "தெட்டு", 9: "தொன்பது"}
_HUNDREDS = {1: "நூறு", 2: "இருநூறு", 3: "முந்நூறு", 4: "நானூறு", 5: "ஐநூறு", 6: "அறுநூறு", 7: "எழுநூறு", 8: "எண்ணூறு", 9: "தொள்ளாயிரம்"}
_THOUSANDS = {1: "ஆயிரம்", 3: "மூவாயிரம்", 4: "நாலாயிரம்", 5: "ஐயாயிரம்", 11: "பதினோராயிரம்", 14: "பதினாலாயிரம்"}
_MONTHS = ["ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்"]
_LETTERS = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "ஏ பி சி டி இ எஃப் ஜி ஹெச் ஐ ஜே கே எல் எம் என் ஓ பி க்யூ ஆர் எஸ் டி யூ வி டபிள்யூ எக்ஸ் ஒய் இசட்".split()))
_WORDS = {"pmkisan": "பி எம் கிசான்", "tnesevai": "டி என் இ சேவை", "scholarships": "ஸ்காலர்ஷிப்ஸ்", "gov": "கவ்", "in": "இன்", "com": "காம்", "org": "ஆர்க்",
          "farmers": "ஃபார்மர்ஸ்", "corner": "கார்னர்", "management": "மேனேஜ்மென்ட்", "quota": "கோட்டா", "helpdesk": "ஹெல்ப் டெஸ்க்", "umang": "உமாங்",
          "voucher": "வவுச்சர்", "bsc": "பி எஸ்சி", "bcom": "பி காம்", "cmchistn": "சி எம் சி ஹெச் ஐ எஸ் டி என்", "sym": "எஸ் ஒய் எம்", "jay": "ஜே ஏ ஒய்"}
_HELPLINES = {"181", "112", "108"}


def number(n: int) -> str:
    def join(head: str, rest: int) -> str:  # நூறு + 5 = நூற்று ஐந்து, ஆயிரம் + 5 = ஆயிரத்து ஐந்து
        if not rest:
            return head
        return (head[:-len("றுx") + 1] + "ற்று" if head.endswith("று") else re.sub("ம்$", "த்து", head)) + " " + number(rest)
    if n < 20:
        return _ONES[n]
    if n < 100:
        tens = _TENS[n // 10]
        if not n % 10:
            return tens
        if n // 10 == 9:
            return "தொண்ணூற்று " + _ONES[n % 10]
        return tens[:-len("து")] + "த்" + _JOINED[n % 10]
    if n < 1000:
        return join(_HUNDREDS[n // 100], n % 100)
    if n < 100_000:
        k = n // 1000
        return join(_THOUSANDS.get(k) or number(k)[:-1] + "ாயிரம்", n % 1000)
    head = number(n // 100_000)
    return ("ஒரு" if head == "ஒன்று" else head) + (" லட்சம்" if not n % 100_000 else " லட்சத்து " + number(n % 100_000))


def digits(s: str) -> str:
    return " ".join(_ONES[int(c)] for c in s if c.isdigit())


def amount(s: str) -> str:
    whole, _, part = s.replace(",", "").partition(".")
    if part == "5" and whole != "0":
        return number(int(whole))[:-1] + "ரை"
    return number(int(whole)) + (" புள்ளி " + digits(part) if part else "")


def _date(m: re.Match) -> str:
    end = "தேதிக்கு" if m[4] else "தேதி"
    return f"{number(int(m[3]))} {_MONTHS[int(m[2]) - 1]} {nth(int(m[1]))} {end}"


def nth(n: int, end: str = "ாம்") -> str:
    return "முதலாவது" if n == 1 and end == "ாவது" else number(n)[:-1] + end


def _lakhs(m: re.Match) -> str:
    n = m[1].replace(",", "")
    if m[2] == "லட்சத்துக்கு":
        return re.sub("ம்$", "த்துக்கு", number(round(float(n) * 100_000)))
    if m[2] == "லட்சம்" and "." in n and not n.endswith(".5"):  # 1.2 லட்சம் is said as 1,20,000
        return number(round(float(n) * 100_000)) + " ரூபாய்"
    return f"{'ஒரு' if n == '1' else amount(n)} {m[2]} ரூபாய்"


def _latin(m: re.Match) -> str:
    out = []
    for word in re.findall(r"[A-Za-z]+", m[0]):
        out.append(_WORDS.get(word.lower()) or " ".join(_LETTERS[c] for c in word.upper()))
    return (" டாட் " if re.search(r"[a-z]\.[a-z]", m[0]) else " ").join(out)


_NUM = r"(\d[\d,]*\d(?:\.\d+)?|\d(?:\.\d+)?)"
_RUPEE_ENDS = {"-ன்": "ரூபாயின்", "-ம்": "ரூபாயும்", "": "ரூபாய்"}


def say(t: str) -> str:
    t = re.sub(r"https?://(?:www\.)?", "", t)
    t = re.sub(r"(?<![\d.])(\d{1,2})\.(\d{1,2})\.(\d{4})(-க்கு)?", _date, t)
    t = re.sub(rf"\b(\d{{1,2}}) ({'|'.join(_MONTHS)}) (\d{{4}})", lambda m: f"{number(int(m[3]))} {m[2]} {nth(int(m[1]))} தேதி", t)
    t = re.sub(r" \((?:SC|ST|BC|MBC)\)", "", t)  # said just before in Tamil letters
    t = re.sub(r"\b1800[ -]\d{3,4}[ -]\d{3,4}\b|\b0\d{3}-\d{7}\b|\b14408\b", lambda m: digits(m[0]), t)
    t = re.sub(r"\b(\d{3})-ஐ", lambda m: digits(m[1]) + " என்ற எண்ணை" if m[1] in _HELPLINES else number(int(m[1])) + "ஐ", t)
    t = re.sub(r"\b(20\d\d)-(\d\d)\b", lambda m: f"{number(int(m[1]))} {number(int(m[2]))}", t)
    t = re.sub(rf"ரூ\.\s?{_NUM} (லட்சம்|கோடி|லட்சத்துக்கு)(?![{T}])", _lakhs, t)
    t = re.sub(rf"ரூ\.\s?1(?= லட்ச)|ரூ\.\s?1(?![\d,.])|(?<![\d,.])(?<!படிவம் )1(?= [{T}])(?! (?:அல்லது|முதல்|மற்றும்))", lambda m: "ஒரு" + (" ரூபாய்" if m[0].startswith("ரூ") and not t[m.end():].startswith(" லட்ச") else ""), t)
    t = re.sub(rf"ரூ\.\s?{_NUM}(?=\s*(?:லட்ச|இலட்ச|கோடி))", lambda m: amount(m[1]), t)
    t = re.sub(rf"ரூ\.\s?{_NUM}(-ன்|-ம்|)", lambda m: f"{amount(m[1])} {_RUPEE_ENDS[m[2]]}", t)
    t = re.sub(r"\b(\d+)-(?:ம்|ஆம்)(?![%s])" % T, lambda m: nth(int(m[1])), t)
    t = re.sub(r"\b(\d+)-(?:வது|ஆவது)", lambda m: nth(int(m[1]), "ாவது"), t)
    t = re.sub(rf"{_NUM}\s?%", lambda m: amount(m[1]) + " சதவீதம்", t)
    t = re.sub(_NUM, lambda m: amount(m[1]), t)
    t = re.sub(r"[A-Za-z]+(?:[.-][A-Za-z]+)*", _latin, t)
    t = re.sub(r"\s*/\s*", " அல்லது ", t)
    t = re.sub(r"\s*\(\s*", ", ", t)
    t = re.sub(r"\s*\)\s*(?=[,.;:?])", "", t)
    t = re.sub(r"\)\s*$", "", t)
    t = re.sub(r"\)\s*", ", ", t)
    t = re.sub(r"[;:]", ",", t)
    t = re.sub(r"['\"“”‘’]|@", " ", t).replace("-", " ")
    return re.sub(r"\s+([,.?])", r"\1", re.sub(r"\s+", " ", t)).strip(" ,")
