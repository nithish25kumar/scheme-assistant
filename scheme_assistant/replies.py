"""Reads a reply to the question the app just asked. Knowing the question makes short replies clear:
"illa" is a no, "என் பேர்ல தான்" says who owns the land, and "3 weeks" is a number of days.
"""
from __future__ import annotations

import re
from datetime import date

T = "\u0b80-\u0bff"
_NUM = r"(\d+(?:\.\d+)?)"
UNKNOWN = object()

_DONT_KNOW = r"\bi (?:really |honestly )?(?:don'?t|do not) know\b|^\s*(?:i )?(?:really |honestly )?(?:don'?t know|do not know|not sure|no idea|can'?t say|skip)\b|தெரியாது|தெரியல|தெரியவில்லை"
# "No" and "yes" settle the reply when they open it, unless they belong to a phrase such as "no job".
_NO_FIRST = rf"^\s*(?:no|nope|nah|never|not (?:yet|really|at all))\b(?! (?:one|body|job|work|income|family|land|support|help|sons?|daughters?|house|gas|child\w*)\b)|^\s*(?:இல்லை|கிடையாது|வேண்டாம்)(?![{T}])(?=.*\S)"
_YES_FIRST = rf"^\s*(?:yes|yeah|yep|yup|ya|y|true|ok|okay|sure|correct|right|of course)\b|^\s*(?:ஆம்|ஆமா|ஆமாம்|ஆமாங்க|சரி)(?![{T}])"
_NEGATIVE = rf"\b(?:no|not|never|none|nobody|nothing|neither|without|n)\b|n't\b|\bcannot\b|இல்லை|வில்லை|தில்லை|கிடையாது|இல்லாத|மாட்டே|வேண்டாம்"
_POSITIVE = rf"\b(?:have|has|had|do|does|did|is|are|am|was|got|own|can|will|ready|always|everyone|all)\b|உள்ளது|இருக்க|இருக்கிற|இருந்த|உண்டு|தயார|முடியும்|கிறேன்|கிறோம்|கிறார்|கிறாள்|கிறான்|கிறது|வேன்(?![{T}])|வோம்(?![{T}])|ஆச்சு|யாச்சு|விட்டது|விட்டேன்|விட்டார்|தான்(?![{T}])|ந்துச்சு"

_YES_NO: dict[str, tuple[str, str]] = {  # field: (means yes, means no); checked before the general words
    "owns_farmland": (r"\bmy (?:own )?name\b|\bmine\b|என் பெயர|சொந்த", r"\b(?:father|dad|mother|mom|husband|wife|brother|grandfather|uncle|family)\b|\blease|\brent|அப்பா|அம்மா|தாத்தா|கணவர|மனைவி|மாமனார|அண்ணன்|குத்தகை"),
    "landless": (r"\bno land\b|நிலம் (?:எதுவும் )?இல்லை", r"\bacres?\b|ஏக்கர்"),
    "farms_land": (r"\b(?:grow|farm|cultivat|paddy|crops?|vegetables?)|நெல்|பயிர்|விவசாய|சாகுபடி", r"\$^"),
    "cultivates_directly": (r"\bmyself\b|\bourselves\b|\bon my own\b|நானே|நாங்களே", r"\b(?:tenant|leased? out|someone else|others)\b|குத்தகைக்கு (?:விட்|கொடு)"),
    "has_water_source_with_pump": (r"\bshar(?:e|ed|ing)\b|\bbore|\bmotor|\bpump|போர்|மோட்டார்|பம்ப", r"\$^"),
    "in_other_pension_scheme": (r"\b(?:pf|epf|esi|nps)\b|பி\.?எஃப்|இ\.?எஸ்\.?ஐ", r"\$^"),
    "unemployed": (r"\b(?:no|any|a|without) (?:job|work)\b|\b(?:can't|cannot|can not|unable to|not able to|don't|doesn't|not) (?:go to |go for )?work|\bat home\b|\bhouse ?wife\b|வேலை (?:எதுவும் |எதுவுமே )?இல்லை|வேலைக்கு(?:ப்)? ?போகவில்லை|போக முடிய|வீட்டில் தான்",
                   r"\b(?:work|works|working|job|salary|employed)\b|வேலைக்கு(?:ப்)? ?போகிற|வேலை செய்கிற|வேலை பார்"),
    "self_employed": (r"\b(?:own|self|myself)\b|சொந்த|சுய", r"\b(?:company|salary|employer|factory|office)\b|கம்பெனி|சம்பள|நிறுவன"),
    "family_government_job": (r"\b(?:government|govt)\b|அரசு", r"\$^"),
    "family_government_or_elected": (r"\b(?:government|govt|elected|mla|mp|councillor|mayor)\b|அரசு|எம்\.?எல்\.?ஏ|கவுன்சிலர்", r"\$^"),
    "pregnant_or_new_mother": (r"\b(?:months?|weeks?|pregnant|expecting|baby|born|gave birth|delivered)\b|மாத|கர்ப்ப|பிறந்|பிரசவ", r"\$^"),
    "new_child_is_girl": (r"\b(?:girl|daughter|female)\b|பெண்|மகள்", r"\b(?:boy|son|male)\b|மகன்|ஆண்"),
    "disadvantaged_card": (r"\b(?:e-?shram|ration|job card|nfsa|pmjay|anganwadi|asha|pm-?kisan)\b|ஷ்ரம்|ரேஷன்|அட்டை|அங்கன்வாடி|ஆஷா", r"\$^"),
    "household_has_lpg": (r"\b(?:cylinder|indane|hp gas|bharat gas)\b|சிலிண்டர்", r"\bfire ?wood\b|விறகு"),
    "destitute": (r"\b(?:no one|nobody|alone|no income|no family|no support|no help|orphan)\b|(?:யாரும்|ஆளும்|ஆள்) (?:\S+ )?(?:இல்லை|\S*வில்லை|\S*தில்லை)|ஆதரவு(?:ம்)? இல்லை|வருமான(?:ம்|மும்) இல்லை|தனியாக",
                  r"\b(?:sons?|daughters?|children|family|brother|husband) (?:\w+ )?(?:looks?|takes?|supports?|gives?|sends?|helps?)\b|(?:மகன்|மகள்|பிள்ளை)\S* (?:\S+ )?(?:பார்த்துக்|கவனி|பணம்)"),
    "first_higher_course": (r"\b(?:first|straight|right after|after (?:12|school|plus))\b|முதல்|பள்ளி முடித்", r"\b(?:second|already|before|earlier|another)\b|இரண்டாவது|ஏற்கெனவே|முன்பே"),
    "government_quota_seat": (r"\bcounsell?ing\b|\bgovernment quota\b|கவுன்சிலிங்|கலந்தாய்வு|அரசு ஒதுக்கீ", r"\bmanagement\b|நிர்வாக|மேனேஜ்மென்ட்"),
    "management_quota_seat": (r"\bmanagement\b|\bnri quota\b|நிர்வாக|மேனேஜ்மென்ட்", r"\bcounsell?ing\b|\bmerit\b|கவுன்சிலிங்|கலந்தாய்வு"),
    "distance_course": (r"\bdistance\b|\bcorrespondence\b|தொலை|அஞ்சல்", r"\bregular\b|\bfull[- ]?time\b|ரெகுலர்|நேரடி"),
    "legal_separation": (r"\b(?:court|certificate)\b|கோர்ட்|நீதிமன்ற|சான்று", r"\$^"),
    "family_owns_car": (r"\bcar\b|\bjeep\b|\bvan\b|கார்", r"\b(?:bike|scooter|two[- ]wheeler|cycle|bus)\b|பைக்|ஸ்கூட்டர்|வண்டி"),
    "electricity_over_3600_units": (r"\b(?:over|above|more than)\b|மேல்", r"\b(?:less|below|under|only|low)\b|குறைவ|மட்டும்"),
    "couple_of_legal_age": (r"\bboth\b|இருவரும்|இரண்டு பேரும்", r"\$^"),
}

_CHOICE: dict[str, tuple[tuple[str, str], ...]] = {
    "gender": (("female", r"\b(?:female|woman|women|lady|girl|wife|mother|she)\b|பெண்|மகள்|மாணவி|பொம்பள"), ("male", r"\b(?:male|man|gent|boy|he|father)\b|ஆண்|மகன்|மாணவன்")),
    "state": (("tamil_nadu", r"\btamil ?nadu\b|\btn\b|தமிழ் ?நா|தமிழக|\b(?:chennai|madurai|salem|erode|coimbatore|trichy|tirunelveli|vellore)\b"), ("other", r"\b(?:kerala|karnataka|andhra|telangana|puducherry|pondicherry|other)\b|கேரள|கர்நாடக|ஆந்திர|புதுச்சேரி|வேறு")),
    "area": (("rural", r"\bvillage\b|\brural\b|\bpanchayat\b|கிராம|ஊராட்சி"), ("urban", r"\b(?:town|city|urban|municipality|corporation)\b|நகர|மாநகர|டவுன்|சிட்டி")),
    "community": (("dnc", r"\bdnc\b|சீர்மரபின"), ("mbc", r"\bmbc\b|most backward|எம்\.? ?பி\.? ?சி|மிகவும் பிற்"), ("sc", r"\bsc\b|scheduled caste|dalit|adi ?dravid|(?<!பி\.)எஸ்\.? ?சி|ஆதி ?திராவிட|பட்டியல் (?:இன|சாதி)|தலித்"),
                  ("st", r"\bst\b|scheduled tribe|tribal|எஸ்\.? ?டி|பழங்குடி"), ("bc", r"\b(?:bc|obc)\b|backward|பி\.? ?சி|பிற்படுத்த"), ("other", r"\b(?:oc|fc|general|forward|none|other)\b|பொது|ஓ\.? ?சி")),
    "land_type": (("wet", r"\bwet|\bnanjai|நன்செய்|நஞ்சை"), ("dry", r"\bdry|\bpunjai|\brain ?fed|புன்செய்|புஞ்சை|மானாவாரி")),
    "farm_worker_type": (("fishing_or_plantation_worker", r"\bfish|\bestate\b|\bplantation|மீன்|தோட்டத் ?தொழில|தேயிலை|எஸ்டேட்"), ("agricultural_labourer", r"\blabou?r|\bcoolie|\bdaily wage|\bfarm work|\bother people's|கூலி"),
                         ("small_farmer", r"\b(?:small|marginal|tenant|own) (?:farm|land)|\bfarmer\b|\blease|\bi farm\b|(?:சிறு|சின்ன|குறு|குத்தகை) ?விவசாயி|விவசாயி|குத்தகை"), ("none", r"\bnone\b|\bno\b|\bnot\b|\bneither\b|\bnothing\b|இல்லை|வில்லை|தில்லை|கிடையாது")),
    "course": (("phd", r"\bph\.? ?d\b|பிஎச்|முனைவர்"), ("postgraduate", r"\b(?:pg|post ?graduat\w*|m\.? ?(?:a|sc|com|e|tech)|mba|mca)\b|முதுகலை|முதுநிலை|(?<![\u0b80-\u0bff])எம்\.? ?(?:ஏ|எஸ்\.? ?சி|காம்|பி\.? ?ஏ|சி\.? ?ஏ)"),
               ("professional_degree", r"\b(?:b\.? ?e|b\.? ?tech|engineering|mbbs|bds|nursing|b\.? ?ed|ll\.? ?b|law|medical|medicine|agri\w*)\b|பொறியியல்|மருத்துவ|நர்சிங்|செவிலிய|(?<![\u0b80-\u0bff])பி\.? ?(?:இ|டெக்|எட்)(?![\u0b80-\u0bff])"),
               ("diploma", r"\b(?:diploma|polytechnic)\b|டிப்ளம|டிப்ளோம|பாலிடெக்னிக்"), ("iti", r"\biti\b|ஐ\.? ?டி\.? ?ஐ"), ("degree_3_year", r"\b(?:b\.? ?(?:a|sc|com)|bca|bba|degree|ug|arts college)\b|(?<![\u0b80-\u0bff])பி\.? ?(?:ஏ|எஸ்\.? ?சி|காம்|சி\.? ?ஏ|பி\.? ?ஏ)|பட்டப்படிப்பு|டிகிரி|இளங்கலை")),
    "institution": (("kendriya_or_navodaya", r"\b(?:kendriya|navodaya|kv)\b|கேந்திரிய|நவோதயா"), ("aided", r"\baided\b|உதவி ?பெறும்"), ("local_body", r"\b(?:panchayat|municipal|corporation)\b|மாநகராட்சி|நகராட்சி|ஊராட்சி"),
                    ("government_residential", r"\bgovernment residential\b"), ("private", r"\b(?:private|matric\w*|self[- ]financ\w+|cbse)\b|தனியார்|மெட்ரிக்"), ("government", r"\b(?:government|govt|state|anna univ\w*)\b|அரசு")),
    "school_6_to_12": (("aided", r"\baided\b|உதவி ?பெறும்"), ("private_rte_then_government", r"\brte\b|கல்வி உரிமை"), ("private", r"\b(?:private|matric\w*|cbse)\b|தனியார்|மெட்ரிக்"), ("government", r"\b(?:government|govt|panchayat|corporation|municipal)\b|அரசு|மாநகராட்சி|ஊராட்சி")),
    "school_medium": (("tamil", r"\btamil\b|தமிழ்"), ("english", r"\benglish\b|ஆங்கில")),
    "marital_status": (("widowed", r"\bwidow|\bdied\b|\bpassed away\b|\bno more\b|\bdead\b|விதவை|இறந்|காலமா"), ("divorced", r"\bdivorc|விவாகரத்து"), ("unmarried", r"\bun ?married\b|\bnot married\b|\bnever married\b|\bsingle\b|ஆகவில்லை|திருமணம் (?:செய்ய|செய்துகொள்ள)?\S*(?:இல்லை|வில்லை)|ஆகாத|^\s*இல்லை\s*$"),
                       ("deserted", r"\b(?:left|abandon\w*|desert\w*|separated|ran away)\b|கைவிட|விட்டுவிட்டு|விட்டுப்|ஓடி|பிரிந்"), ("married", r"\bmarried\b|\byes\b|\bhusband\b|\bwife\b|திருமணம் ஆ|ஆகிவிட்டது|ஆகிறது|^\s*(?:ஆம்|ஆமா)")),
}


def _amount(t: str) -> float | None:
    unit = r"(?:lakhs?|lacs?|லட்ச|இலட்ச|crores?|கோடி|thousand|ஆயிர)"  # "one plot, 2.5 lakh" is 2.5 lakh, not 1
    m = re.search(rf"{_NUM}\s*({unit})", t, re.I) or re.search(rf"{_NUM}\s*(lakhs?|lacs?|லட்ச|இலட்ச|crores?|கோடி|thousand|ஆயிர|k\b)?", t, re.I)
    if not m:
        return None
    u = (m[2] or "").lower()
    return float(m[1]) * (100_000 if u.startswith(("la", "லட்ச", "இலட்ச")) else 10_000_000 if u.startswith(("cr", "கோ")) else 1000 if u else 1)


def _yes_or_no(field: str, t: str) -> bool | None:
    yes, no = _YES_NO.get(field, (r"\$^", r"\$^"))
    if re.search(_YES_FIRST, t, re.I):
        return True
    if re.search(_NO_FIRST, t, re.I):
        return False
    if field == "tn_domicile_10_years":
        if n := re.search(rf"{_NUM}\s*(?:years?|வருட|ஆண்டு)", t, re.I):
            return float(n[1]) >= 10
        if re.search(r"\bbirth\b|\bborn\b|\balways\b|\bgeneration|பிறந்|பரம்பரை|தலைமுறை|தாத்தா காலத்", t, re.I):
            return True
    if field == "couple_of_legal_age" and (ages := [int(x) for x in re.findall(r"\b(\d\d)\b", t)]):
        if min(ages) < 18 or max(ages) < 21:
            return False
        return True if len(ages) == 2 or min(ages) >= 21 else None
    if field == "electricity_over_3600_units" and (n := _amount(t)):
        return (n * 12 if re.search(r"\bmonth|மாத", t, re.I) else n) > 3600
    negative = bool(re.search(_NEGATIVE, t, re.I))
    if field in ("unemployed", "destitute", "landless"):  # here a "no" inside the reply can mean yes
        if re.search(yes, t, re.I):
            return True
        if re.search(no, t, re.I):
            return negative and field == "unemployed"
    if field == "new_child_is_girl":
        return True if re.search(yes, t, re.I) and not negative else False if re.search(no, t, re.I) and not negative else None
    if negative:
        return False
    if re.search(no, t, re.I):
        return False
    if re.search(yes, t, re.I) or re.search(_POSITIVE, t, re.I):
        return True
    return None


def _choice(field: str, t: str) -> str | None:
    if field == "course" and (m := re.search(r"\b(?:class |std )?(\d{1,2})(?:th|st|nd|rd)?\b(?: ?(?:class|std|standard))?|\+ ?2", t, re.I)) and not re.search(r"\byear\b|வருட|ஆண்டு", t, re.I):
        n = int(m[1]) if m[1] else 12
        if n <= 12:
            return "class_8" if n == 8 else "class_9_to_10" if n in (9, 10) else "class_11_12" if n > 10 else "other"
    if field == "land_acquired":
        year = re.search(r"\b(19\d\d|20\d\d)\b", t)
        back = re.search(rf"{_NUM}\s*(?:years?|வருட|ஆண்டு)", t, re.I)
        when = int(year[1]) if year else date.today().year - float(back[1]) if back else None
        if re.search(r"\bbefore (?:feb\w* )?2019\b|2019\S*\s*(?:முன்|முன்பே)|\b(?:long (?:ago|back)|ancestral|always|generations?)\b|காலத்தில்|பரம்பரை|பூர்வீக|ரொம்ப|மிகவும்", t, re.I) and not (when and when > 2019):
            return "before_feb_2019"
        if when and when < 2019:
            return "before_feb_2019"
        if when == 2019 and re.search(r"\bjan|ஜனவரி", t, re.I):
            return "before_feb_2019"
        if re.search(r"\b(?:inherit\w*|died|death|father|grandfather|mother|husband)\b|இறந்|வாரிசு|அப்பா|தாத்தா|அம்மா|கணவர", t, re.I):
            return "inherited_later" if when or re.search(r"\binherit|வாரிசு|இறந்", t, re.I) else None
        return "bought_later" if when and when > 2019 or re.search(r"\b(?:recently|last year)\b|போன வருட", t, re.I) else None
    return next((v for v, p in _CHOICE.get(field, ()) if re.search(p, t, re.I)), None)


_ORDER = ((1, r"\bfirst\b|\b1st\b|முதல்"), (2, r"\bsecond\b|\b2nd\b|இரண்டா|2-?வது"), (3, r"\bthird\b|\b3rd\b|மூன்றா|3-?வது"), (4, r"\bfourth\b|\b4th\b|நான்கா|4-?வது"))
_ONE = {"one": 1, "single": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "twins": 2,
        "ஒரு": 1, "ஒன்று": 1, "இரண்டு": 2, "மூன்று": 3, "நான்கு": 4, "ஐந்து": 5, "ஆறு": 6, "ஏழு": 7, "எட்டு": 8, "ஒன்பது": 9, "பத்து": 10}


def _number(field: str, t: str) -> float | None:
    if field == "birth_order" and (n := next((k for k, p in _ORDER if re.search(p, t, re.I)), None)):
        return n
    v = _amount(t)
    word = next((n for w, n in _ONE.items() if re.search(rf"(?<![{T}\w]){w}(?![{T}\w])", t, re.I)), None)
    if v is None and not re.search(r"\b(?:no one|nobody)\b", t, re.I):
        v = word
    if field == "days_to_marriage":
        ago = re.search(r"\bago\b|\blast\b|\bover\b|\bgot married\b|^\s*[-\u2212]|முன்பு|போன |கடந்த |முடிந்|ஆகிவிட்டது", t, re.I)
        unit = 7 if re.search(r"\bweek|வார", t, re.I) else 30 if re.search(r"\bmonth|மாத", t, re.I) else 1
        if v is None:
            v = 1 if unit > 1 or re.search(r"\btomorrow\b|நாளை", t, re.I) else 0 if re.search(r"\btoday\b|இன்று", t, re.I) else None
        return None if v is None else round(v * unit) * (-1 if ago else 1)
    if field == "youngest_daughter_age":
        if re.search(r"\b(?:months?|weeks?|days?)\b|மாத|வார|நாள்", t, re.I):
            return int((v or 1) // 12) if re.search(r"\bmonth|மாத", t, re.I) else 0
        if re.search(r"\b(?:just|new) ?born\b|இப்போதுதான் பிறந்|பிறந்த குழந்தை", t, re.I):
            return 0
    if field == "years_deserted" and v is not None and re.search(r"\bmonth|மாத", t, re.I):
        return round(v / 12, 1)
    if field in ("land_acres",) and v is not None:
        return round(v * (0.01 if re.search(r"cent|சென்ட்", t, re.I) else 2.471 if re.search(r"hect|ஹெக்", t, re.I) else 1), 2)
    if field in ("annual_family_income", "own_annual_income") and v is not None:
        if re.search(r"\bmonth|மாத", t, re.I):
            v *= 12
        elif re.search(r"\b(?:a|per) day\b|\bdaily\b|தினம்|ஒரு நாளைக்கு", t, re.I):
            return None
    if field == "family_monthly_pension":
        if (v is None or v < 100) and re.search(_NEGATIVE, t, re.I):
            return 0
    if v is None and re.search(_NEGATIVE, t, re.I) and field not in ("age", "birth_order", "class_7_marks"):
        return 0
    return v if v is None or field in ("land_acres", "years_deserted", "class_7_marks") else int(v)


def read_reply(field: str, text: str, kind: str):
    """The value, UNKNOWN for "I don't know", or None if this doesn't answer the question. text is already in written form."""
    if re.search(_DONT_KNOW, text, re.I):
        return UNKNOWN
    if len(text.split()) > 16:
        return None
    return _yes_or_no(field, text) if "bool" in kind else _choice(field, text) if "Literal" in kind else _number(field, text)
