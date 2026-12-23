"""Reads eligibility facts from a person's own sentence, in Tamil or English, with fixed patterns.

It is careful on purpose. A missed fact costs one more question; a wrong fact can give a wrong
verdict. So it skips anything doubtful, and the page shows every fact it read so the person can fix it.
The words of a question ("Can I get the widow pension?") are not read as facts about the person.
"""
from __future__ import annotations

import re
import unicodedata

from .details import Clause, add_details
from .numbers import digits
from .profile import Profile
from .spoken import written

T = "\u0b80-\u0bff"  # Tamil letters and signs
_NUM = r"(\d+(?:\.\d+)?)"

_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
          "ஒரு": 1, "ஒன்று": 1, "இரண்டு": 2, "ரெண்டு": 2, "இரு": 2, "மூன்று": 3, "மூணு": 3, "நான்கு": 4, "நாலு": 4, "ஐந்து": 5, "அஞ்சு": 5,
          "ஆறு": 6, "ஏழு": 7, "எட்டு": 8, "ஒன்பது": 9, "பத்து": 10}
_UNIT = r"(?:lakhs?|லட்ச\S*|இலட்ச\S*|thousand|ஆயிர\S*|crores?|கோடி\S*|acres?|ஏக்கர்\S*|hectares?|ஹெக்டேர்\S*|cents?|சென்ட்\S*|years?|வருட\S*|ஆண்டு\S*|வய[தச]\S*|" \
        r"daughters?|sons?|girls?|boys?|girl|boy|பெண்\S*|ஆண்\S*|மகள்\S*|மகன்\S*)"

_RELATIVES = {
    "daughter": r"\bdaughters?\b|(?<![{T}])மகள்|(?<![{T}])மகளு|பொண்ணு".replace("{T}", T),
    "son": r"\bsons?\b|மகன்|மகனு|பையன்",
    "wife": r"\bwife\b|மனைவி",
    "husband": r"\bhusband\b|கணவர|கணவன|புருஷ|வீட்டுக்காரர்",
    "father": r"\b(?:father|dad|daddy|grandfather|grandpa|granddad)\b|அப்பா|தந்தை|தாத்தா",
    "mother": r"\b(?:mother|mom|mum|mummy|grandmother|grandma|granny)\b(?!-in-law)|அம்மா|பாட்டி",
    "brother": r"\bbrother\b|அண்ணன்|தம்பி|சகோதரன்",
    "sister": r"\bsister\b|அக்கா|தங்கை|சகோதரி",
}
_FEMALE = {"daughter", "wife", "mother", "sister"}
_ME = r"\b(?:i|i'm|i've|me|myself)\b|நான்|நானே|எனக்கு|என்னை|என்னிடம்"

_EN_QUESTION = r"\b(?:can|could|will|would|shall|should|do|does|did|am|is|are|which|what|when|where|who|how|why)\b"
_TA_QUESTION = rf"கிடைக்குமா|முடியுமா|லாமா|வேண்டுமா|தகுதியா|உண்டா|கிடைக்கும்\s*$|(?<![{T}])(?:என்ன(?![{T}])|என்னென்ன|எவ்வளவு|எப்படி|எந்த(?!.*(?:இல்லை|ில்லை|கிடையாது|மாட்டே))|எங்கே|எங்கு|எப்போது|யார்|ஏன்)|\S+[ாோ]\s*\?"
_NEG_EN = r"\b(?:no|not|never|nobody|none|neither|nor|without|cannot)\b|n't\b"
_NEG_TA = r"இல்லை|இல்ல(?![்])|இல்லாத|இல்லாம|கிடையாது|ில்லை|மாட்டே"
_FAMILY = r"\b(?:family|household|nobody|no one|none of us|anyone)\b|குடும்ப|யாரும்|யாருக்கும்|எவரும்"

# Names of schemes hold words such as "widow" and "farmer" that say nothing about the person.
_SCHEME_WORDS = re.compile(
    r"\b(?:old age|widow'?s?|deserted wi(?:fe|ves)|unmarried women|disability|differently abled) pension\b|\bpost[- ]matric\b|"
    r"\bincome certificate\b|\b(?:chief|prime) minister\S*|\bpm[- ]?kisan\b(?! beneficiary)|"
    r"(?:விதவை|முதியோர்|மாற்றுத்திறனாளி\S*|கைவிடப்பட்ட பெண்கள்|திருமணமாகாத பெண்கள்)\s+(?:உதவித்தொகை|ஓய்வூதிய)\S*|முதலமைச்சர\S*|"
    r"பெண் குழந்தை\S*\s+(?:பாதுகாப்பு|திட்ட)\S*|புதுமைப் பெண்\S*|உழவர் பாதுகாப்பு\S*", re.I)


# Dotted short forms, so that the dot is not read as the end of a sentence.
_SHORT_FORMS = (
    (r"\b([bm])\. ?(tech|sc|com|ed|e|a|b\.?a)\b\.?", r"\1\2"), (r"\bph\. ?d\b\.?", "phd"),
    (r"பி\. ?எஸ்\.? ?சி\.?", "bsc"), (r"எம்\. ?எஸ்\.? ?சி\.?", "msc"), (r"பி\. ?காம்\.?", "bcom"), (r"பி\. ?டெக்\.?", "btech"),
    (rf"(?<![{T}])பி\. ?இ\.?(?![{T}])", "be"), (rf"(?<![{T}])பி\. ?ஏ\.?(?![{T}])", "ba"),
    (r"எம்\. ?பி\. ?சி\.?", "MBC"), (r"எஸ்\. ?சி\.?", "SC"), (r"எஸ்\. ?டி\.?", "ST"), (rf"(?<![{T}])பி\. ?சி\.?(?![{T}])", "BC"),
    (r"பி\. ?பி\. ?எல்\.?", "BPL"), (r"ஐ\. ?டி\. ?ஐ\.?", "ITI"),
)


def _normal(text: str) -> str:
    t = written(text).replace("\u2019", "'")
    t = re.sub(r"(?<=\d),(?=\d)", "", t)
    t = re.sub(r"\b(rs|dr|st|std|no)\.\s*", r"\1 ", t, flags=re.I)
    for p, plain in _SHORT_FORMS:
        t = re.sub(p, plain, t, flags=re.I)
    t = digits(t)
    words = "|".join(sorted(_WORDS, key=len, reverse=True))
    return re.sub(rf"(?<![{T}\w])({words})(?=\s+{_UNIT})", lambda m: str(_WORDS[m[1].lower()]), t, flags=re.I)


def _money(text: str) -> int | None:
    """The first amount in the text, in rupees."""
    m = re.search(rf"{_NUM}\s*(lakhs?|lacs?|லட்ச|இலட்ச|crores?|கோடி|thousand|ஆயிர|k\b)?", text, re.I)
    if not m:
        return None
    unit = (m[2] or "").lower()
    scale = 100_000 if unit.startswith(("lakh", "lac", "லட்ச", "இலட்ச")) else 10_000_000 if unit.startswith(("crore", "கோடி")) \
        else 1000 if unit.startswith(("thousand", "ஆயிர", "k")) else 1
    return round(float(m[1]) * scale)


_MONTHLY = r"\b(?:a|per|every|each) month\b|\bmonthly\b|மாதம்|மாத |மாதத்"
_YEARLY = r"\b(?:a|per|every|each) year\b|\b(?:yearly|annual|annually)\b|ஆண்டு|வருட"


def _amount(after: str, clause: str, per: str) -> int | None:
    v = _money(after)
    if v is None:
        return None
    if per == "year" and re.search(_MONTHLY, clause, re.I):
        return v * 12
    if per == "month" and re.search(_YEARLY, clause, re.I):
        return v // 12
    return v


def _told_in_question(s: str) -> list[str]:
    """Facts inside an English question: "Can my 62 year old mother get it?", "Can I join as a tailor?"."""
    if not re.search(r"\b(?:i|my|we|our|me)\b", s, re.I):
        return []
    out = []
    people = r"(?:mother|father|wife|husband|son|daughter|sister|brother|grandmother|grandfather)"
    if m := re.search(rf"\bmy ({people}),? ?who (.+?)(?=\b(?:get|gets|apply|join|receive|claim|qualify|take|open|still|also|be)\b|[?,]|$)", s, re.I):
        out.append(f"my {m[1]} {m[2]}")
    if m := re.search(rf"\bmy (?:(\d{{1,3}})[- ]?years?[- ]old )({people})\b|\bmy ({people}),? (?:who is |aged |is )(\d{{1,3}})\b", s, re.I):
        out.append(f"my {m[2] or m[3]} is {m[1] or m[4]}")
    elif m := re.search(r"\b(?:an? )?(\d{1,3})[- ]?years?[- ]old\b((?: \w+){0,3})|\baged (\d{1,3})\b|\bat (?:the age of |age )?(\d\d)\b(?! ?(?:%|percent|per cent))", s, re.I):
        out.append(f"I am {m[1] or m[3] or m[4]}")
        if m[2]:
            out.append(f"I am a{m[2]}")
    if m := re.search(r"\bwith (?:an? |only |just )?(\d+ ?(?:%|percent|per cent) disab\w+|[\d.]+ (?:acres?|hectares?|cents)[^?,]*)", s, re.I):
        out.append(f"I have {m[1]}")
    if m := re.search(r"\bas an? ((?!main|member|new|small farmer|benefici)[a-z][\w -]{3,40})", s, re.I):
        out.append(f"I am a {m[1]}")
    if m := re.search(r"\bwithout (?:an? |any )?((?:bank|savings) account|land|job|husband|gas connection)", s, re.I):
        out.append(f"I have no {m[1]}")
    if m := re.search(r"\binsure my (\w+)", s, re.I):
        out.append(f"I grow {m[1]}")
    return out


def _told_in_tamil_question(c: str) -> str:
    """The part of a Tamil question that describes the person: "45 வயது விதவையான எனக்கு" in "... உதவித்தொகை கிடைக்குமா?"."""
    m = re.search(rf"^(.+?(?:எனக்கு|என்னால்|நான்|எங்களுக்கு|(?:அம்மா|அப்பா|மனைவி|கணவரு|மகளு|மகனு|தாத்தா|பாட்டி)\S*க்கு))(?=\s)", c)
    if m and re.search(rf"{_NUM}|[{T}]+(?:ான|ுள்ள|உள்ள|படிக்கும்|செய்யும்|இல்லாத|வாங்கும்|பெறும்)\s", m[1]):
        return re.sub(r"(?<=[\u0b80-\u0bff])(?:ான|உள்ள) (?=எனக்கு|நான்|என்னால்)", " ", m[1]) if "விதவை" not in m[1] else m[1]
    m = re.search(rf"^((?:என்|எங்கள்|நான்|எனக்கு)\s.*?(?:{_NUM}\s*(?:வயது|ஏக்கர்|சதவீத|%)\S*|படிக்கும்|செய்யும்|உள்ள|வைத்துள்ள|இல்லாத)(?:\s+(?:மகன்|மகள்|அம்மா|அப்பா|மனைவி|கணவர்)\S*)?)(?=\s)", c)
    return m[1] if m else ""


def _clauses(text: str) -> list[tuple[str, bool]]:
    """(clause, is it negative). Question parts are dropped."""
    out: list[tuple[str, bool]] = []
    for s in re.split(r"(?<=[?!;\n])|(?<!\d)\.|\.(?!\d)", text):
        s = s.strip()
        if not s:
            continue
        if re.search(rf"[{T}]", s):
            # A Tamil sentence can run on without commas, so also break after a finite verb.
            s = re.sub(rf"(உள்ளது|உள்ளன|உள்ளேன்|இருக்கிறது|இருக்கு|இருக்கிறேன்|உண்டு|இல்லை|வில்லை|கிறேன்|கிறோம்|கிறார்|கிறாள்|கிறான்|முடித்துவிட்டு|ஆகிவிட்டது)(?![{T}])\s*", r"\1, ", s)
            for c in re.split(r",|\sமற்றும்\s|\sஆனால்\s|\band\b|\bbut\b", s):
                c = c.strip()
                if c and re.search(_TA_QUESTION, c) and not re.search(rf"(?:எனக்கு|நான்)\s.*{_NUM}\s*வய[தச]", c):
                    c = _told_in_tamil_question(c)
                if c:
                    out.append((c, bool(re.search(_NEG_TA, c)) or bool(re.search(_NEG_EN, c, re.I))))
            continue
        if s.endswith("?") or re.match(_EN_QUESTION, s, re.I):
            # Keep "I am 45 and own land" in "I am 45 and own land, can I get it?" and in "Can I get it if I am 45?".
            told = re.search(r"\bif (?:i|my|we)\b.*", s, re.I)
            ask = re.search(r"(?:^|[,\s])(?:(?:so|and|but)\s+)?(?:can|could|will|would|shall|should|do|does|did|am|is|are|which|what|when|where|who|how)\s+"
                            r"(?:i|we|my|he|she|they|it|the|scheme|schemes|benefits?|any|there|much|to|about)\b", s, re.I)
            for c in _told_in_question(s if not ask else s[ask.start():]):
                out.append((c, bool(re.search(_NEG_EN, c, re.I))))
            s = told[0] if told else s[:ask.start()] if ask else ""
        carried, head = False, ""
        for c in re.split(r",|;|\band\b|\bbut\b|\bor\b|\bwho\b|\bwhile\b", s, flags=re.I):
            c = c.strip()
            if not c:
                continue
            own = bool(re.search(_NEG_EN, c, re.I))
            # "Nobody pays tax, works for the government or gets a pension": the later verbs are negative too.
            fresh = re.match(r"(?:i|i'm|i've|my|we|our|he|she|they|am|is|are|was|have|has|hold|own|live|the)\b", c, re.I) and not (head and re.match(r"(?:has|is|was)\b", c, re.I))
            neg = own or (carried and not fresh)
            if own:
                head = "nobody " if re.search(r"\b(?:nobody|no one|none)\b", c, re.I) else ""
            elif neg:
                c = head + c
            carried = neg and (not own or bool(re.search(r"\b(?:nobody|no one|none|neither|do not|don't|does not|doesn't)\b", c, re.I)))
            out.append((c, neg))
    return out


def _who(clause: str) -> str | None:
    if re.search(_ME, clause, re.I):
        return "me"
    return next((k for k, p in _RELATIVES.items() if re.search(p, clause, re.I)), None)


_TRADE = r"\b(?:carpenter|blacksmith|goldsmith|potter|tailor|mason|barber|washerman|washerwoman|cobbler|sculptor|locksmith|" \
         r"garland maker|basket (?:maker|weaver)|toy maker|boat maker|fishing net maker|stone breaker)\b|" \
         r"தச்ச|கொல்லர|கொல்லன|குயவ|தையல்|கொத்தனார|சலவைத் தொழில|முடி ?திருத்து|செருப்பு தை|பூ கட்ட|பூ தொடு|மாலை கட்ட|சிற்பி|கூடை பின்ன"
_COMMUNITY = (
    ("dnc", r"\bDNC\b|\bdenotified\b|சீர்மரபின"),
    ("mbc", r"\bMBC\b|most backward|மிகவும் பிற்படுத்தப்பட்ட|எம்\.?பி\.?சி"),
    ("bc", r"\bBC\b|\bbackward (?:class|community)|பிற்படுத்தப்பட்ட|(?<!ம்)(?<!ம்\.)பி\.?சி(?![{T}])".replace("{T}", T)),
    ("sc", r"\bSC\b|scheduled caste|ஆதி ?திராவிட|பட்டியல் ?(?:இன|சாதி)|பட்டியலின|எஸ்\.?சி"),
    ("st", r"\bST\b(?=$|[\s,./])(?! ?(?:street|\d))|scheduled tribe|பழங்குடி|எஸ்\.?டி"),
    ("other", r"\b(?:OC|FC|general category|forward community)\b|பொதுப் ?பிரிவு"),
)
_COURSES = (
    ("phd", r"\bph\.?d\b|முனைவர்"),
    ("postgraduate", r"\b(?:post ?graduate|m\.?a|m\.?sc|m\.?com|mba|mca)\b|எம்\.?(?:ஏ|எஸ்\.?சி|காம்|பி\.?ஏ|சி\.?ஏ)(?![\u0b80-\u0bff])|முதுகலை|முதுநிலை"),
    ("professional_degree", r"\b(?:(?-i:BE)|b\.?tech|engineering|mbbs|bds|nursing|b\.?ed|ll\.?b|agriculture degree)\b|பொறியியல்|மருத்துவப் ?படிப்பு|செவிலியர் ?படிப்பு|பி\.?(?:இ|ஈ|டெக்|எட்)(?![\u0b80-\u0bff])|எம்\.?பி\.?பி\.?எஸ்"),
    ("degree_3_year", r"\b(?:b\.?a|b\.?sc|b\.?com|bca|bba|(?:3|three)[- ]year degree)\b|இளங்கலை|இளநிலை|3 ஆண்டு பட்ட|பி\.?(?:ஏ|எஸ்\.?சி|காம்|சி\.?ஏ|பி\.?ஏ)(?![\u0b80-\u0bff])"),
    ("diploma", r"\b(?:diploma|polytechnic)\b|டிப்ளமோ|டிப்ளோமா|பாலிடெக்னிக்"),
    ("iti", r"\biti\b|ஐ\.?டி\.?ஐ"),
)
_SCHOOL = (
    ("kendriya_or_navodaya", r"\b(?:kendriya|navodaya|kv)\b|கேந்திரிய|நவோதயா"),
    ("aided", r"\b(?:government|govt)?[- ]?aided\b|உதவி ?பெறும்"),
    ("private", r"\b(?:private|self[- ]financ\w+) (?:\w+ )?(?:school|college|university)|தனியார்"),
    ("local_body", r"\b(?:panchayat|corporation|municipal) school|மாநகராட்சிப் ?பள்ளி|ஊராட்சி\S* பள்ளி"),
    ("government", r"\b(?:government|govt) (?:\w+ ){0,2}(?:school|college|iti|polytechnic)|அரசு(?:ப்|க்)? ?(?:பள்ளி|கல்லூரி|மேல்நிலை|உயர்நிலை|கலை|ஐடிஐ|ITI|பாலிடெக்னிக்)"),
)
_SCHOOL_SPAN = r"\b6(?:th)?\s*(?:to|-|–)\s*12|6\s*(?:-ஆம்|-ம்|ஆம்|ம்)?\s*(?:வகுப்பு)?\s*(?:முதல்|-|–)\s*12"
_GOV_JOB = r"\b(?:government|govt) (?:\w+ )?(?:job|service|employee|servant|staff|teacher|clerk|officer|driver)\b|" \
           r"\bwork(?:s|ed|ing)? (?:for|in|with) (?:the |a )?(?:\w+ )?(?:government|govt)\b|\bretired .*\b(?:government|govt)\b|" \
           r"அரசு(?:ப்|ப் பள்ளி| பள்ளி)? ?(?:பணி|வேலை|ஊழிய|ஆசிரிய)"


def read_facts(text: str) -> dict:
    told = _normal(text)
    text = _SCHEME_WORDS.sub(" ", told)
    clauses = _clauses(text)
    whole = " , ".join(c for c, _ in clauses)
    f: dict = {}

    # Whose details are these? "My father is 74" describes the father, who would get the benefit.
    relatives = [k for k, p in _RELATIVES.items() if any(re.search(p, c, re.I) for c, _ in clauses)]
    pregnant = r"\bpregnant\b|\bexpecting a (?:baby|child)\b|கர்ப்ப|கருவுற்"
    person = "me"
    carrying = last = None
    seen: list[Clause] = []
    for c, _ in clauses:
        last = _who(c) or last
        if re.search(pregnant, c, re.I) and last in ("wife", "daughter", "sister"):
            carrying = last
            break
    if carrying:
        person = carrying
    elif len(relatives) == 1 and not any(re.search(_ME, c, re.I) for c, _ in clauses):
        person = relatives[0]
    if person in ("son", "daughter") and person != carrying:
        pass  # set below, only if the child is a student: otherwise the parent is the one applying
    elif person in _FEMALE:
        f["gender"] = "female"
    elif person != "me":
        f["gender"] = "male"

    subject = person if person != "me" else None
    for c, neg in clauses:
        has = lambda p: re.search(p, c, re.I)  # noqa: E731, B023
        birth = has(r"\b(?:gave birth|just had|delivered|newborn|had a baby)\b|பிரசவ|குழந்தை பிறந்")
        who = _who(c)
        if birth and who in ("son", "daughter"):  # the baby, not the person speaking
            who = "me" if person in ("son", "daughter") else person
            person = who
        subject = who or (subject if has(pregnant) or not has(r"\b(?:we|our)\b|எங்க") else None)
        mine = subject == person or (subject is None and not carrying)
        seen.append(Clause(c, neg, subject, mine))
        family = bool(has(_FAMILY))
        household = has(r"\b(?:we|our|house|home)\b|எங்க|வீட்டில்|வீட்டுல")

        def put(field, value):
            f.setdefault(field, value)

        # Age
        age = has(rf"\b(?:i am|i'm|aged?|is|he's|she's|turned)\s*(?:about\s*)?(\d{{1,3}})\b(?!\s*(?:%|percent|acres?|cents?|hectares?|lakh|th\b|rupees|days|months|weeks))") \
            or has(r"\b(\d{1,3})[- ]?(?:years?|yrs?)[- ]?old\b") or has(r"(\d{1,3})\s*வய(?:து|தி|தா|சு)") or has(r"வய(?:து|சு)\s*(\d{1,3})")
        a_girl = has(r"\bdaughter|\b(?:baby|little) girl|\bgirl child|மகள்|மகளு|பெண் ?குழந்தை|பொண்ணு")
        if age and int(age[1]) <= 120 and not neg and not has(r"\bsterili|\bfamily planning|\bgroom|குடும்பக் ?கட்டுப்பா|கருத்தடை|மாப்பிள்ளை|மணமகன"):
            if a_girl or subject == "daughter":
                f["youngest_daughter_age"] = min(int(age[1]), f.get("youngest_daughter_age", 120))
                if person == "daughter" and int(age[1]) >= 18:
                    put("age", int(age[1]))
            elif mine and person != "son" and not has(r"\bson\b|குழந்தை|மகன்|\bbaby\b|\bchild\b"):
                put("age", int(age[1]))
            elif person == "son" and int(age[1]) >= 18:
                put("age", int(age[1]))

        # Who they are
        if mine and not neg:
            if has(rf"\b(?:woman|female|lady|housewife|widow)\b|(?<![{T}])(?<!\d )பெண்(?!\s*குழந்தை)(?=$|[\s,.])|நான் 1 பெண்(?=$|\s)|மாணவி|விதவை|இல்லத்தரசி|ஆதரவற்றவள்") and not a_girl and not household:
                put("gender", "female")
            elif has(rf"\b(?:a man|male|widower)\b|மாணவன்|(?<![{T}])ஆண்(?=\s*$)|நான் (?:ஒரு )?ஆண்(?=\s|$)"):
                put("gender", "male")
            for value, p in _COMMUNITY:
                if re.search(p, c, 0 if value == "st" else re.I):
                    put("community", value)
                    break
        if has(r"\btamil ?nadu\b|தமிழ்நாட|தமிழக"):
            put("state", "tamil_nadu")
        if not neg and has(r"\b(?:in|from) (?:a |our |my |the )?(?:small |remote )?village\b|\brural area\b|கிராமத்தில்|கிராமத்துல|கிராமத்தை"):
            put("area", "rural")
        elif not neg and has(r"\blive in (?:a |the )?(?:town|city)\b|\burban area\b|நகரத்தில்|நகரத்துல"):
            put("area", "urban")

        # Money
        if has(r"\bbpl\b|\bbelow (?:the )?poverty|வறுமைக் ?கோட்டு|பி\.?பி\.?எல்"):
            put("below_poverty_line", not neg)
        if has(r"\b(?:bank|savings|post office) (?:savings )?account\b|வங்கி(?:யில்)?(?:க்)? ?(?:சேமிப்பு(?:க்)? ?)?கணக்கு|சேமிப்பு(?:க்)? ?கணக்கு|\b(?:sbi|canara|indian bank|iob|post office|jan dhan) (?:savings )?(?:account|a/c)\b") and mine \
                and not has(r"\b(?:want|open|need|sukanya)\b|தொடங்க|திறக்க|செல்வமகள்"):
            put("has_bank_account", not neg)
        # "I don't pay tax" says nothing about the rest of the family, and the rules ask about the family.
        if has(r"\bincome ?tax\b|வருமான ?வரி") and (not neg or family):
            put("pays_income_tax", not neg)
        exempt = has(r"\bclass (?:iv|4)\b|\bgroup d\b|நான்காம் ?நிலை")
        if has(_GOV_JOB) and not exempt and (family or household or subject in ("me", "wife", "husband", None) or neg) and (not neg or family):
            put("family_government_job", not neg)
        if has(r"\bpension\b|ஓய்வூதிய|பென்ஷன்") and not has(r"\b(?:approve|apply|bribe)"):
            m = has(rf"\bpension (?:of |is |: ?)?(?:about )?(?:rs |₹|rupees )?{_NUM}.*|{_NUM}\s*(?:rupees |ரூபாய் ?)?(?:.{{0,12}})(?:pension|ஓய்வூதிய|பென்ஷன்)|(?:ஓய்வூதிய|பென்ஷன்)\S*\s*(?:ரூ ?|₹)?{_NUM}.*")
            if m and not neg and (v := _amount(m[0], c, "month")) and v >= 200:
                put("family_monthly_pension", v)
            elif neg and family:
                put("family_monthly_pension", 0)
        if has(r"\bpublic office\b|\b(?:an? )?(?:mla|mp|mayor|minister)\b|எம்\.?எல்\.?ஏ|எம்\.?பி\.?யாக|அமைச்சர்|மேயர்|(?:நகராட்சி|மாநகராட்சி|மாவட்ட ஊராட்சி)த்? ?தலைவ|\b(?:municipal|municipality|corporation|district panchayat) (?:chair\w+|president|mayor)"):
            if neg and family:
                put("family_public_office", False)
            elif not neg and subject in ("me", "husband", "wife"):
                put("family_public_office", True)
        if neg and family and has(r"\bpractis\w* (?:a|any)? ?profession|\bprofessional\b|\bdoctor\b|\blawyer\b|மருத்துவர்|வழக்கறிஞர்"):
            put("family_registered_professional", False)
        if m := has(r"\b(?:income|earns?|salary|wages?|makes(?= (?:about |around |only |rs |₹)*\d))\b(.*)|வருமானம்(.*)|சம்பள(.*)|சம்பாதி"):
            v = None if neg else _amount(next((g for g in m.groups() if g), "") or c, c, "year")
            if v is None and not neg:
                v = _amount(c, c, "year") if not age else None
            if v is not None and v >= 1000:
                if has(r"\b(?:family|parents?|our|we|household|father|mother|dad|mum|mom|husband and i)\b|குடும்ப|பெற்றோ|எங்க|அப்பா|அம்மா"):
                    put("annual_family_income", v)
                elif subject == "me" or has(r"\bmy\b|என் |என்னுடைய"):
                    put("own_annual_income", v)
        if m := has(r"\b(?:assets?|property)\b(.*)|சொத்து(.*)"):
            v = 0 if neg else _money(m[0]) or _money(c)
            if v is not None and mine:
                put("fixed_assets", v)

        # Land and farming
        landless = has(r"\blandless\b|நிலமற்ற|நிலமில்லா")
        lease = has(r"\bleased?\b|\btenant\b|குத்தகை")
        labourer = has(r"\b(?:farm|agricultural|field) (?:labou?rer|worker|coolie)|விவசாய(?:த்|க்)? ?(?:தொழிலாளி|கூலி)")
        plot = has(r"\bland\b(?! records)|\bacres?\b|\bhectares?\b|\bcents\b|நிலம்|நிலமும்|நிலத்|ஏக்கர்|ஹெக்டேர்|சென்ட்") and not has(r"\bhouse ?site\b|வீட்டு ?மனை")
        no_land = plot and neg and has(r"\b(?:own|have|has|any)\b|நில(?:ம்|மும்) (?:எதுவும் )?இல்ல")
        if (landless or no_land) and mine:
            put("landless", True)
            put("owns_farmland", False)
        elif plot and mine and not neg:
            if not lease and (has(r"\bown(?:s|ed)?\b|\bmy (?:own )?(?:farm )?(?:land|name)\b|\b(?:bought|purchased|inherited)\b|\bhave\b") or has(
                    r"சொந்த|என் பெயரில்|வாங்கி|(?:நிலம்|ஏக்கர்|சென்ட்)\s*(?:உள்ளது|இருக்கிறது|இருக்கு|உண்டு)")):
                put("owns_farmland", True)
            if m := has(rf"{_NUM}\s*(acres?|ஏக்கர்|hectares?|ஹெக்டேர்|cents|சென்ட்)"):
                unit = m[2].lower()
                scale = 2.471 if unit.startswith(("hect", "ஹெ")) else 0.01 if unit.startswith(("cent", "செ")) else 1
                put("land_acres", round(float(m[1]) * scale, 2))
            if has(r"\bwet\b|\bnanjai\b|நன்செய்|நஞ்சை"):
                put("land_type", "wet")
            elif has(r"\bdry\b|\bpunjai\b|புன்செய்|புஞ்சை"):
                put("land_type", "dry")
            year = has(r"\b(19\d\d|20\d\d)\b|(20\d\d|19\d\d)-")
            y = int(year[1] or year[2]) if year else None
            bought, inherited = has(r"\b(?:bought|purchased)\b|வாங்கி"), has(r"\binherited\b|வாரிசு|பூர்வீக")
            if y and y < 2019 and (has(r"\bsince\b|முதல்|இருந்து") or bought or inherited):
                put("land_acquired", "before_feb_2019")
            elif y and y > 2019 and inherited:
                put("land_acquired", "inherited_later")
            elif y and y > 2019 and bought:
                put("land_acquired", "bought_later")
        if mine and labourer and not has(r"\bnot an?\b|தொழிலாளி இல்ல"):
            put("farm_worker_type", "agricultural_labourer")
        if mine and not neg:
            if has(r"\b(?:small|marginal|tenant) farmer\b|(?:சிறு|குறு|குத்தகை) ?(?:மற்றும் குறு )?விவசாயி"):
                put("farm_worker_type", "small_farmer")
            elif has(r"\b(?:inland fish\w*|plantation worker|tea estate worker)\b|தோட்டத் ?தொழிலாளி"):
                put("farm_worker_type", "fishing_or_plantation_worker")
            if not labourer and has(r"\bfarmer\b|\bi farm\b|\bfarm (?:it|on|my|our|\d)|\bfarming\b|\bcultivat|விவசாயி|விவசாயம் (?:செய்|பண்)|பயிர் ?செய்|பயிரிட"):
                put("farms_land", True)
            if not labourer and has(r"\bcultivat\w+ (?:it|the land|my land)? ?(?:myself|directly)|\bfarm it myself\b|நானே (?:பயிர்|விவசாய|உழுது)|நேரடியாக(?:ப்)? ?பயிர்"):
                put("cultivates_directly", True)
            if has(r"\b(?:bore ?well|pump ?set|well with (?:a )?(?:pump|motor))\b|பம்பு ?செட்|கிணறு.*மோட்டார்|போர்வெல்") and not has(r"\b(?:want|need)\b|வேண்டும்"):
                put("has_water_source_with_pump", True)

        # Work
        if mine and not neg:
            if has(r"\b(?:ready|willing|volunteer)\b.*\b(?:manual|physical|labour|unskilled)|உடலுழைப்பு.*தயார்|கூலி ?வேலை.*தயார்"):
                put("will_do_manual_work", True)
            if has(_TRADE):
                put("traditional_trade", True)
            if has(r"\bself[- ]?employed\b|\bmy own (?:shop|business)\b|சுய ?தொழில்|சொந்த(?:த்|மாக)? ?(?:தொழில்|கடை)"):
                put("self_employed", True)
        if not neg and subject in ("husband", "wife", "son", "daughter") and person != subject and has(r"\bvishwakarma\b|விஸ்வகர்மா|விஷ்வகர்மா"):
            put("family_member_in_vishwakarma", True)
        if mine and (has(r"\bunemployed\b|\bjobless\b|வேலையில்லா|வேலையற்ற") or (neg and has(r"\b(?:a|any|no) job\b|(?<!அரசு )(?<!அரசு)வேலை(?:யும்)? இல்ல"))) \
                and not family and not has(r"\bgovernment|அரசு"):
            put("unemployed", True)
        if mine and not neg and has(r"\b(?:epfo?|esic?|nps|provident fund)\b"):
            put("in_other_pension_scheme", True)

        if not neg and has(r"\bgetting married\b|\b(?:my|her|our|daughter's|sister's) (?:wedding|marriage) (?:is|will)\b|(?:திருமணம்|கல்யாணம்) (?:நடக்க|வைத்திருக்|நிச்சய)"):
            put("getting_married", True)

        # Household
        if has(r"\b(?:lpg|gas) (?:connection|cylinder|stove)|கேஸ்|எரிவாயு|சிலிண்டர்") and not has(r"\b(?:want|need|get|free)\b|வேண்டும்|இலவச"):
            put("household_has_lpg", not neg)
        if not neg and has(r"\bdeprivation declaration\b|உறுதிமொழி"):
            put("poor_household", True)
        if not neg and has(r"\be-?shram\b|\bnfsa\b|\bpm-?jay\b|\bjob card\b|இ-?ஷ்ரம்|ஈ-?ஷ்ரம்|வேலை ?அட்டை|\b(?:anganwadi|asha) worker\b"):
            put("disadvantaged_card", True)

        # Pregnancy and children
        if has(pregnant):
            if mine:
                put("pregnant_or_new_mother", not neg)
                if not neg:
                    put("gender", "female")
        elif birth and mine and not neg:
            put("pregnant_or_new_mother", True)
            if m := has(r"\b(?:just had|gave birth to|delivered) (?:a |an |our |my )?(?:baby )?(son|boy|daughter|girl)|(ஆண்|பெண்) குழந்தை பிறந்"):
                put("new_child_is_girl", (m[1] or "").lower() in ("daughter", "girl") or m[2] == "பெண்")
        if re.search(rf"{pregnant}|\bbirth\b|\bbaby\b|பிரசவ|பிறந்", whole, re.I) and not neg:
            if has(r"\b(?:first|1st) (?:child|baby|pregnancy|delivery)|முதல் (?:குழந்தை|பிரசவ|முறை)|முதல் கர்ப்ப"):
                put("birth_order", 1)
            elif has(r"\b(?:second|2nd) (?:child|baby|pregnancy|delivery)|இரண்டாவது (?:குழந்தை|பிரசவ|முறை)|2-?(?:வது|ஆவது) குழந்தை"):
                put("birth_order", 2)
        if not birth:
            girls = has(rf"{_NUM}\s*(?:daughters?|girls?|girl child\w*|மகள்|பெண்)")
            boys = has(rf"{_NUM}\s*(?:sons?|boys?|மகன்|ஆண்)")
            if girls and not has(r"\bold\b"):
                put("daughters", int(float(girls[1])))
            if boys and not has(r"\bold\b"):
                put("sons", int(float(boys[1])))
            if neg and has(r"\b(?:sons?|boys?|male child)\b|மகன் இல்ல|ஆண் குழந்தை\S* இல்ல"):
                put("sons", 0)

        # Study
        span = has(_SCHOOL_SPAN)
        past = has(r"\bstudied\b|\bcompleted\b|\bpassed\b|\bfinished\b|படித்த|முடித்த")
        teaching = has(r"\bteacher\b|ஆசிரிய")
        school = next((v for v, p in _SCHOOL if has(p)), None)
        if school and not neg and not teaching and subject in (None, person, "son", "daughter"):
            if span or past:
                if span and school in ("government", "aided", "private"):
                    put("school_6_to_12", school)
            else:
                put("institution", school)
        if mine or subject in ("son", "daughter"):
            now = re.sub(rf"(?:\bafter (?:class )?\d+\w*|{_SCHOOL_SPAN}).*?(?=\s|$)", " ", c, flags=re.I)
            if not (past or teaching or neg):
                studying = re.search(r"\bstud(?:y|ies|ying|ent)\b|\bdoing\b|\bjoin\w*\b|\bin (?:class|std|iti|college|polytechnic)\b|\b(?:first|second|third|final|1st|2nd|3rd)[- ]year\b|முதல் வருட|(?:1|2|3)-?(?:ம்|ஆம்) ஆண்டு|\bpursuing\b|\bcourse\b|படிக்|படிப்ப|மாணவ|சேர", now, re.I)
                level = next((v for v, p in _COURSES if re.search(p, now, re.I)), None)
                n = re.search(r"\b(?:class|std|standard|grade)\s*(\d{1,2})\b|\b(\d{1,2})(?:th)? (?:class|std|standard)\b|(\d{1,2})\s*-?\s*(?:ஆம்|ம்|வது)?\s*வகுப்பு|(\+2)", now, re.I)
                if studying and level:
                    put("course", level)
                elif studying and n:
                    k = 12 if n[4] else int(n[1] or n[2] or n[3])
                    value = "class_8" if k == 8 else "class_9_to_10" if k in (9, 10) else "class_11_12" if k in (11, 12) else "other" if k < 8 else None
                    if value:
                        put("course", value)
                if studying and subject in ("son", "daughter") and "gender" not in f and (person == subject or "age" not in f):
                    f["gender"] = "female" if subject == "daughter" else "male"
            if has(r"\b(?:class 7|7th)\b|7\s*-?\s*(?:ஆம்|ம்)\s*வகுப்பு") and (m := has(rf"{_NUM}\s*(?:%|percent|சதவீத)")):
                put("class_7_marks", float(m[1]))
        if has(r"\btamil[- ]medium\b|தமிழ் ?வழி"):
            put("school_medium", "tamil")
        elif has(r"\benglish[- ]medium\b|ஆங்கில ?வழி"):
            put("school_medium", "english")
        if has(r"\bgovernment quota\b|அரசு ஒதுக்கீ"):
            put("government_quota_seat", not neg)
        if not neg and has(r"\brecogni[sz]ed\b|அங்கீகரிக்கப்பட்ட") and has(r"\bcollege|\binstitut|கல்லூரி|நிறுவன") and re.search(r"\btamil ?nadu\b|தமிழ்நாட|தமிழக", whole, re.I):
            put("recognised_tn_college", True)
        if not neg and has(r"\bfirst (?:degree|higher|course after school)|முதல் பட்ட|முதல் உயர்"):
            put("first_higher_course", True)
        if not neg and has(r"\b(?:distance|correspondence) (?:course|education|mode)|தொலைதூர|தொலைநிலை"):
            put("distance_course", True)

        # Social security
        if (mine or subject == "husband") and not has(r"\bnot a widow|விதவை இல்ல"):
            left = has(r"\bhusband (?:has )?(?:left|deserted|abandoned)|\bdeserted\b|\babandoned\b|(?:விட்டுப்|விட்டு|பிரிந்து) (?:போ|சென்|ஓடி)|கைவிட")
            if has(r"\bwidow(?:er|ed)?\b|\bhusband (?:has )?(?:died|passed away)|\bhusband is no more|\blost my husband|விதவை|(?:கணவ|வீட்டுக்கார)\S* (?:இறந்|காலமா|இல்லை)|கணவரை இழந்"):
                put("marital_status", "widowed")
                if not has(r"\bwidower\b"):
                    f["gender"] = "female"
            elif has(r"\bunmarried\b|\bnever married\b|\bnot married\b|(?:திருமண|கல்யாண)(?:ம்|மே) ?(?:ஆகவில்லை|ஆகல|ஆகாத|செய்யவில்லை)|(?:திருமண|கல்யாண)மாகாத"):
                put("marital_status", "unmarried")
            elif not neg and has(r"\bdivorced\b|\bdivorcee\b|விவாகரத்து"):
                put("marital_status", "divorced")
            elif left and not neg:
                put("marital_status", "deserted")
                f["gender"] = "female"
                if m := has(rf"{_NUM}\s*(?:years?|வருட|ஆண்டு)"):
                    put("years_deserted", float(m[1]))
            elif mine and not neg and has(r"\bmarried\b|திருமணம் ஆன|திருமணமான|கல்யாணம் ஆன"):
                put("marital_status", "married")
        if has(r"\b(?:legal|court) separation\b|\bseparation certificate\b|பிரிவுச் ?சான்று|நீதிமன்ற(?:ப்)? ?பிரிவு"):
            put("legal_separation", not neg)
        if mine and (has(r"\bdestitute\b|ஆதரவற்ற") and not neg or neg and has(r"\b(?:support|look after|take care of) ?(?:me|him|her)?\b|ஆதரவு|கவனிக்க")):
            put("destitute", True)
        if mine and (m := has(rf"{_NUM}\s*(?:%|percent|சதவீத\S*|சதவிகித\S*)")) and has(r"\bdisab|\bhandicap|\bblind|ஊன|மாற்றுத் ?திறன"):
            put("disability_percent", int(float(m[1])))

    # "I have one daughter and just had a son": the new child is the second.
    if f.get("pregnant_or_new_mother") and "birth_order" not in f and "new_child_is_girl" in f and ("daughters" in f or "sons" in f):
        f["birth_order"] = f.get("daughters", 0) + f.get("sons", 0) + 1
    add_details(seen, text, told, f, _money)
    return _valid(f)


def _valid(facts: dict) -> dict:
    """Drop any value outside what the profile allows."""
    good = {}
    for k, v in facts.items():
        try:
            good[k] = getattr(Profile(**{k: v}), k)
        except ValueError:
            pass
    return good


_YES = r"^\s*(?:yes|yeah|yep|y|true|ok|sure|correct)\b|^\s*(?:ஆம்|ஆமா|உள்ளது|இருக்கு|இருக்கிறது|உண்டு|சரி|தயார்)"
_NO = r"^\s*(?:no|nope|not|n|never|none|don't|i don't)\b|^\s*(?:இல்லை|இல்ல|கிடையாது|வேண்டாம்)"
_DONT_KNOW = r"^\s*(?:i )?(?:don'?t know|do not know|not sure|no idea|skip)\b|தெரியாது|தெரியல|தெரியவில்லை"
UNKNOWN = object()


def read_answer(field: str, text: str, options: dict[str, tuple[str, str]] | None = None):
    """The answer to the question just asked, UNKNOWN for "I don't know", or None if this is not an answer."""
    t = _normal(text).strip()
    if re.search(_DONT_KNOW, t, re.I):
        return UNKNOWN
    told = read_facts(text)
    if field in told:
        return told[field]
    if len(t.split()) > 6:
        return None
    value = None
    kind = str(Profile.model_fields[field].annotation)
    if "bool" in kind:
        value = False if re.search(_NO, t, re.I) else True if re.search(_YES, t, re.I) else None
    elif "Literal" in kind:
        low = t.lower().strip(" .!")
        exact = [k for k, labels in (options or {}).items() if low in (k, *(x.lower() for x in labels))]
        value = exact[0] if len(exact) == 1 else None
    else:
        v = _money(t)
        if v and field == "days_to_marriage" and re.search(r"^\s*[-\u2212]|\bago\b|முன்பு|முன்னாடி|ஆகிவிட்டது", t, re.I):
            v = -v
        if v is None:
            words = [n for w, n in _WORDS.items() if re.search(rf"(?<![{T}\w]){w}(?![{T}\w])", t, re.I)]
            v = words[0] if len(words) == 1 else 0 if re.search(_NO, t, re.I) else None
        elif "float" in kind:
            v = float(re.search(_NUM, t)[1])
        if v is not None and field == "land_acres":
            v = v * 0.01 if re.search(r"cent|சென்ட்", t, re.I) else v * 2.471 if re.search(r"hect|ஹெக்", t, re.I) else v
        if v is not None and field in ("annual_family_income", "own_annual_income") and re.search(_MONTHLY, t, re.I):
            v *= 12
        value = v
    return None if value is None else _valid({field: value}).get(field)
