"""Facts that need the whole message rather than one clause, or a second look at a clause.

facts.py splits the message into clauses and reads the plain facts. This adds what the schemes ask
for beyond those: how the land was acquired, earlier loans, a baby's age, assets, the wedding date
and so on. The same rule holds: anything doubtful is left out and asked about instead.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta

T = "\u0b80-\u0bff"
N = r"(\d+(?:\.\d+)?)"
_SPOUSES = ("me", "husband", "wife", None)
_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")
_MONTHS_TA = ("ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்")

_EXCLUSIONS = r"\b(?:no|none of the|not? (?:\w+ )*any|nor any)\b[^.]*\bexclu|\bfalls? under (?:any|no)\b[^.]*\bexclu|விலக்கு[^.]*(?:இல்லை|வராது|வரவில்லை|பொருந்தாது)"
_LOAN = r"\bloan\b|கடன"
_LOAN_KIND = r"\b(?:government|govt|central|state|pmegp|mudra|svanidhi|self[- ]employment|scheme|subsid\w+|business)\b|அரசு|முத்ரா|சுய ?தொழில்|மானியக்|திட்ட|தொழில்"
_NOT_A_TRADE = r"\bfood delivery\b|\bdelivery (?:boy|agent|partner|man|company)\b|\b(?:(?:auto|taxi|cab|lorry|truck|bus|van) driver|driver|electrician|plumber|painter|welder|mechanic|software|shopkeeper|security guard|clerk|cook|waiter|" \
               r"(?:grocery|provision|tea|mobile|vegetable|stationery|medical|clothes?) (?:shop|stall|store|vendor|seller|repair))\b|\bdrive an? (?:auto|taxi|cab|lorry|van)\b|" \
               r"ஆட்டோ ஓட்ட|டாக்ஸி ஓட்ட|வேன் ஓட்ட|லாரி ஓட்ட|ஓட்டுநர்|மளிகை|டீ ?கடை|தேநீர்க் ?கடை|எலக்ட்ரீஷியன்|பிளம்பர்|பெயிண்டர்|மெக்கானிக்|காய்கறி (?:கடை|விற்)|செக்யூரிட்டி"
_MORE_TRADES = r"\b(?:tailoring|stitch(?:es|ing)? (?:clothes|blouses|dresses)|(?:make|makes|making) (?:clay |mud |earthen )?(?:pots|idols|dolls|toys|garlands|baskets|mats|brooms|boats|locks|gold jewell?ery|jewell?ery|shoes|slippers|chappals|fishing nets)|" \
               r"pottery|carpentry|masonry|bricklayer|weav\w+ (?:baskets?|mats?)|cut(?:s|ting)? hair|(?:hair )?salon|laundry|wash(?:es|ing)? clothes|(?:tie|ties|string|strings|stringing|tying) (?:\w+ )?(?:flowers|garlands)|" \
               r"stone (?:carver|carving|breaker|breaking)|sculptor|goldsmith|blacksmith|cobbler|mend(?:s|ing)? shoes|basket ?maker|coir weaver)\b|" \
               r"துணி தை|தையல்|பானை|மண்பாண்ட|மர ?வேலை|தச்சு|ஆசாரி|பொற்கொல்ல|நகை செய்|பூ ?மாலை|பூக் ?கட்ட|பாய் (?:பின்ன|முடை)|கூடை (?:பின்ன|முடை)|முடி ?(?:திருத்|வெட்ட)|சலூன்|சலவை|" \
               r"பொம்மை செய்|வலை பின்ன|படகு செய்|சிலை செய்|சிற்ப|கல் ?உடைக்க|இரும்புப் ?பட்டறை|கொல்லுப் ?பட்டறை|கொத்தன|கொத்து வேலை|மேஸ்திரி"


@dataclass
class Clause:
    text: str
    negative: bool
    subject: str | None
    mine: bool

    def has(self, p: str):
        return re.search(p, self.text, re.I)


def years_back(text: str, today: date) -> float | None:
    """How many years ago, from "3 years ago", "last year" or "in 2021"."""
    if m := re.search(rf"{N}\s*years?\s*(?:ago|back|before)|{N}\s*(?:வருட|ஆண்டு)\S*\s*(?:முன்|முன்பு|முன்னாடி)", text, re.I):
        return float(m[1] or m[2])
    if m := re.search(rf"{N}\s*months?\s*(?:ago|back)|{N}\s*மாத\S*\s*(?:முன்|முன்பு)", text, re.I):
        return float(m[1] or m[2]) / 12
    if re.search(r"\blast year\b|(?:கடந்த|போன) (?:ஆண்டு|வருட)", text, re.I):
        return 1
    if re.search(r"\bthis year\b|\blast month\b|\brecently\b|இந்த (?:ஆண்டு|வருட)|(?:கடந்த|போன) மாத", text, re.I):
        return 0.1
    if m := re.search(r"\b(19[5-9]\d|20[0-4]\d)\b", text):
        return today.year - int(m[1])
    return None


def add_details(clauses: list[Clause], text: str, told_text: str, f: dict, money, today: date | None = None) -> None:
    today = today or date.today()
    whole = " , ".join(c.text for c in clauses)
    put = f.setdefault
    told = lambda p: re.search(p, whole, re.I)  # noqa: E731
    context = lambda p: re.search(p, text, re.I)  # noqa: E731
    if context(r"\b(?:as|i am|i'm) an? small (?:farmer|landholder)|சிறு ?விவசாயி(?:யாக|\s)"):
        put("farms_land", True)
    _land(clauses, whole, text, f, today)
    _nobody(told_text, f)
    _exclusions(clauses, f)
    _work(clauses, whole, f, today)
    _other_work(f, whole)
    _children(clauses, whole, text, f, today)
    _study(clauses, whole, f)
    _support(clauses, whole, text, f, money)

    if re.search(r"\bno\b[^.?]{0,60}\b(?:epf|esi|nps|pf)\b|\bnot (?:in|a member of|covered by)\b[^.?]{0,40}\b(?:epf|esi|nps|pf)\b", text, re.I):
        f["in_other_pension_scheme"] = False
    if told(r"\bnot in any (?:other )?(?:pension|insurance)|\bnot (?:in|covered by) (?:another|any other) (?:pension )?scheme"):
        put("in_other_pension_scheme", False)
    if "age" not in f:
        for c in clauses:
            if m := re.fullmatch(r"\s*(?:just |only |now )?([1-9]\d)\s*", c.text):  # "never married, 57"
                f["age"] = int(m[1])
                break
            if m := c.has(r"\b(?:i have|i've|has|have|i) (?:just )?(?:completed|crossed|turned|finished) (\d\d)\b(?!\s*(?:years? of|%|acres|months))|(?:எனக்கு|அப்பாவுக்கு|அம்மாவுக்கு|தாத்தாவுக்கு|பாட்டிக்கு|கணவருக்கு|மனைவிக்கு) (\d\d)(?:\s*(?:ஆகி|முடிந்|தாண்டி|ஆகிறது)|\s*$)"):
                f["age"] = int(m[1] or m[2])
                break
    if context(r"\bwedding|\bmarr(?:y|ied|iage|ies|ying)\b|\bbride|\bannan se+r|திருமண|கல்யாண|மணமக|அண்ணன் ?சீர்"):
        _wedding(clauses, whole, text, f, money, today)
    for c in clauses:
        # "Our income is 1 lakh", or just "income 1 lakh": the schemes for girls, brides and students count the family's.
        if "annual_family_income" not in f and any(k in f for k in ("daughters", "getting_married", "course", "new_child_is_girl")) \
                and c.has(r"\bincome\b|வருமானம்") and not c.has(r"\b(?:my|i|tax)\b|என் |என்னுடைய|எனக்கு|வரி") and (v := money(c.text)) and v >= 1000:
            monthly = c.has(r"\bmonth|மாத")
            f["annual_family_income"] = v * 12 if monthly else v
            if f.pop("own_annual_income", None) is not None and f.get("unemployed") is False:
                f.pop("unemployed")
    if "gender" not in f:
        if context(r"\b(?:can|could|will|would|is|for|does|should) my (?:wife|mother|mom|mum|sister|grandmother|grandma|mother-in-law)\b|(?:அக்கா|தங்கை|அம்மா|மனைவி|பாட்டி|மாமியார)[\u0b80-\u0bff]*க்கு"):
            put("gender", "female")
        elif context(r"\b(?:can|could|will|would|is|for|does|should) my (?:father|dad|brother|grandfather|grandpa|father-in-law)\b|(?:தம்பி|அண்ண|அப்பா|தாத்தா|மாமனார)[\u0b80-\u0bff]*க்கு"):
            put("gender", "male")
    if context(r"\balready (?:have|has|opened|got|in|joined|a member of) (?:an? |one |my )?(?:apy|atal)|\b(?:apy|atal pension) (?:account )?already\b|ஏற்கெனவே (?:ஒரு |1 )?அடல்|அடல்[^.?]{0,30}ஏற்கெனவே[^.?]{0,20}(?:உள்ள|சேர்ந்|இருக்)"):
        put("has_apy_account", True)
    if context(r"\b(?:she|my (?:only )?daughter|this girl) already has (?:an? |one )?(?:\w+ )?(?:sukanya|account)|\balready (?:opened|have) (?:an? |one )?(?:sukanya )?(?:account )?(?:for|in the name of) (?:her|my (?:only )?daughter)\b") and not context(r"\b(?:elder|older|first|other|second) (?:daughter|girl|one)"):
        put("daughter_already_has_account", True)
    for level in (r"b\.? ?(?:a|sc|com)|bca|bba|பி\.? ?(?:ஏ|எஸ்\.? ?சி|காம்)|ba|bsc|bcom", r"m\.? ?(?:a|sc|com)|mba|mca|எம்\.? ?(?:ஏ|எஸ்\.? ?சி|காம்)", r"diploma|டிப்ளமோ", r"iti|ஐடிஐ"):
        if len(re.findall(rf"(?<![\w.])(?:{level})(?![\w])", whole, re.I)) > 1 and told(r"\b(?:finished|completed|did|have|passed|after)\b|முடித்|படித்து|பிறகு"):
            put("repeats_same_stage", True)
    if context(r"\bNRI\b(?! quota)|\bnon[- ]resident indian|வெளிநாடு வாழ்"):
        put("non_resident_indian", not told(r"\bnot an? nri\b"))
    if told(r"\b(?:management|nri) quota\b|\bspot admission|நிர்வாக ஒதுக்கீ|மேனேஜ்மென்ட்"):
        put("management_quota_seat", not told(r"\bnot\b[^,]*\b(?:management|nri) quota"))
    if any(not c.negative and c.has(r"\b(?:get|getting|have|receive|receiving|hold)\b[^,]*\b(?:another|other|different) scholarship|வேறு (?:\S+ )?உதவித்தொகை\S* (?:\S+ )?(?:பெறு|வாங்கு|வாங்கி|கிடைக்கிறது|வருகிறது)") for c in clauses):
        put("keeps_other_scholarship", True)
    if any(c.has(r"\bpiped gas\b|\bpng\b|\bgas pipeline\b|குழாய் ?(?:எரிவாயு|கேஸ்)|பைப் ?கேஸ்") for c in clauses):
        put("household_has_piped_gas", not any(c.negative and c.has(r"\bpiped|\bpng|குழாய்|பைப்") for c in clauses))
    if told(r"\b(?:cannot|can't|can not|unable to|not able to) work\b|வேலைக்கு(?:ப்)? ?போக (?:முடிய|இயல)|வேலை செய்ய முடிய"):
        put("unemployed", True)
    if f.get("youngest_daughter_age", 0) >= 13 and "daughters" not in f:
        put("age", f["youngest_daughter_age"])  # she is the one who would apply
    if f.get("course") and "annual_family_income" not in f and "own_annual_income" not in f \
            and (m := re.search(r"(?:\b(?:annual|yearly) income\b|(?:ஆண்டு|வருட) ?வருமானம்)([^,.]*(?:\.\d[^,.]*)?)", whole, re.I)) and (v := money(m[1])) and v >= 1000:
        f["annual_family_income"] = v
    if told(r"\bwe are (?:very )?poor\b|\b(?:a|very) poor (?:family|household)\b|ஏழைக் ?குடும்ப|நாங்கள் ஏழை"):
        put("poor_household", True)
    if told(r"\baccounts? (?:in|at|with) (?:\w+ ){0,3}(?:bank|post office)\b"):
        put("has_bank_account", True)
    for c in clauses:
        # Own tax is a different fact from tax in the family.
        if c.has(r"\btax(?:es)?\b|வருமான ?வரி") and not c.has(r"\bprofession") and c.subject in ("me", None):
            if c.negative:
                if f.get("pays_income_tax") is not False:  # that already covers the person
                    put("pays_tax_self", False)
            elif c.subject == "me" or f.get("pays_income_tax"):
                put("pays_tax_self", True)
        if c.has(r"\b(?:epf|pf|esi|nps|pm-?sym|shram yogi)\b|\bpension scheme|பி\.?எஃப்|(?:இ|ஈ)\.?எஸ்\.?ஐ|ஓய்வூதியத் ?திட்ட") and c.negative and (c.mine or c.subject is None):
            put("in_other_pension_scheme", False)
        elif c.has(r"\b(?:epf|pf|esi|pm-?sym|shram yogi)\b|பி\.?எஃப்|(?:இ|ஈ)\.?எஸ்\.?ஐ") and c.mine and not c.negative:
            put("in_other_pension_scheme", True)
        if not c.negative and c.mine:
            if c.has(r"\b(?:adi ?dravid\w*|arunthathiyar|dalit)\b|தலித்|அருந்ததிய"):
                put("community", "sc")
            elif c.has(r"\btribal\b"):
                put("community", "st")
            elif c.has(r"\bOBC\b"):
                put("community", "bc")
        if not c.negative and c.has(r"\bvillagers?\b(?! (?:officer|administrative|panchayat|office))|\brural\b|கிராமவாசி|கிராமத்தில|கிராமத்துல|கிராமத்தை|கிராமம்"):
            put("area", "rural")
        elif not c.negative and c.has(r"\b(?:live|lives|living|stay|staying|reside|residing) in (?:\w+ )?(?:chennai|\w+ (?:city|town))\b(?! district)|\b(?:city|town) (?:dweller|resident)|சென்னையில|நகரில|மாநகர|நகர்ப்புற"):
            put("area", "urban")
        if c.has(r"\b(?:no|without|never had)\b[^,]*\b(?:gas|lpg|cylinder)\b|\bonly (?:use |have |on )?(?:a )?(?:fire ?wood|wood stove)\b|(?:கேஸ்|சிலிண்டர்|எரிவாயு)\S* (?:இணைப்பு )?இல்ல"):
            put("household_has_lpg", False)
        elif not c.negative and c.has(r"\b(?:have|has|got|use) (?:an? |the )?(?:indane|hp|bharat|lpg|cooking) ?(?:gas|cylinder)\b"):
            put("household_has_lpg", True)


def _land(clauses, whole, text, f, today) -> None:
    put = f.setdefault
    land = r"\bland\b|\bacres?\b|\bfields?\b|\bpatta\b|\bfarm\b|நில|ஏக்கர்|வயல்|பட்டா"
    for c in clauses:
        if c.has(r"\b(?:father|dad|mother|mom|mum|husband|wife|grandfather|grandpa|grandmother|brother|uncle|son|parents?)(?:'s|s'|-in-law's)? name|(?:அப்பா|தந்தை|அம்மா|தாத்தா|கணவர்|கணவன்|மனைவி|அண்ணன்|தம்பி|மாமனார்|பெற்றோர்)\S*\s+(?:பெயரில்|பேரில்)") \
                and re.search(land, whole, re.I) and not c.negative and not re.search(r"\bmy own name|came to my name|என் பெயருக்கு|என் பெயரில்", whole, re.I):
            f["owns_farmland"] = False
        if c.has(r"\bnotified\b|அறிவிக்கப்ப") and c.has(r"\bcrop|\bvillage|\barea|பயிர|ஊர|பகுதி|கிராம"):
            put("crop_and_area_notified", not c.negative and not c.has("அறிவிக்கப்படவில்லை"))
        if c.has(r"\bland records?\b|நில ?(?:ஆவண|பதிவேட)") and c.has("2019"):
            put("in_land_records_aug_2019", not c.negative)
        water = r"\b(?:open |bore ?|tube ?)?wells?\b(?=[^a-z]|$)|\bpump\w*\b|\bwater source\b|\bmotor\b|கிணறு|போர்வெல்|மோட்டார|பம்ப|நீர் ?ஆதார"
        if c.has(water):
            if c.negative and c.has(r"\b(?:no|any|without|have|has)\b|இல்ல"):
                put("has_water_source_with_pump", False)
            elif c.has(r"\bpump|\bmotor\b|\bbore|\btube|மோட்டார|பம்ப|போர்வெல்|ஆழ்துளை") and not c.has(r"\b(?:want|need|buy)\b|வேண்டும்"):
                put("has_water_source_with_pump", True)
        if c.mine and not c.negative and (c.has(r"(?:\b(?:i|we|and) |^\s*)(?:grow|raise|plant|sow|planted|sowed|farm)\b|\bgrowing\b|\bcultivat|\b(?:planted|sowed|sown)\b|சாகுபடி|பயிர் ?(?:செய்|வை|போட்)|பயிரிட்")):
            put("farms_land", True)
        if c.mine and not c.negative and c.has(r"\bcoolie\b[^,]*\b(?:farm|field|agri)|\b(?:farm|field|agricultur\w+) (?:work|labou?r|coolie|wages)\b|\bwork\w* (?:for (?:daily )?wages )?(?:on|in) (?:other|others'?|other people's|someone(?: else)?'s) (?:\w+ )?(?:farms?|fields?|lands?)|"
                                            r"விவசாயக் ?கூலி|வயல் ?வேலை|வயல\S* .{0,12}கூலி|கூலி .{0,12}வயல|(?:மற்றவர்|பிறர்|அடுத்தவர்)\S* (?:நில|வயல்|தோட்ட)\S* .*வேலை|விவசாய வேலை"):
            put("farm_worker_type", "agricultural_labourer")
        if c.mine and not c.negative:
            if c.has(r"\binland fish|\bfish(?:es|ing|erman|ermen|erwoman)?\b[^,]*\b(?:ponds?|lakes?|tanks?|rivers?|reservoirs?|dams?)\b|உள்நாட்டு ?மீன|(?:குள|ஏரி|ஆற்ற|அணை|நீர்த்தேக்க)\S*\s.*மீன்") \
                    or c.has(r"\b(?:tea|coffee|rubber|cardamom) (?:estate|plantation|garden)|\bplantation (?:work|labou?r)|தேயிலை|(?:காபி|ரப்பர்|ஏலக்காய்)த்? ?தோட்ட"):
                f["farm_worker_type"] = "fishing_or_plantation_worker"
        if c.mine and c.has(r"\bleased? (?:it |them |the land |my land )?out\b|\bgiven (?:it )?(?:out )?(?:on|for) lease|\brented (?:it )?out|குத்தகைக்கு(?:க்)? ?(?:விட்|கொடுத்|தந்)"):
            f.update(owns_farmland=True, cultivates_directly=False, farms_land=False)
        if c.mine and c.negative and c.has(r"\b(?:do not|don't|not|never|no longer) (?:\w+ )?(?:farm|cultivat|till)|(?:பயிர்|விவசாயம்|சாகுபடி) செய்(?:யவில்லை|வதில்லை)"):
            f.update(farms_land=False, cultivates_directly=False)
    if f.get("cultivates_directly") is False and f.get("farm_worker_type") is None \
            and any(c.negative and c.has(r"\blabou?r|\bcoolie|\bfarm work|கூலி") for c in clauses):
        f["farm_worker_type"] = "none"

    # Someone asking about watering their own land is farming it.
    if f.get("owns_farmland") and "farms_land" not in f and re.search(r"\birrigat|\bdrip\b|\bsprinkler|சொட்டு ?நீர்|தெளிப்பு ?நீர்|பாசன", text, re.I):
        f["farms_land"] = True

    # A tenant farms someone else's land and has none of their own unless they say so.
    tenant = re.search(r"\btenant farmer\b|\b(?:farm|cultivat\w+|grow \w+) (?:\w+ ){0,4}(?:leased|rented|lease)\b|\b(?:only|all) (?:\w+ )?leased\b|\bsharecropp|குத்தகை ?விவசாயி|குத்தகை(?:க்கு)? (?:நிலத்தில்|எடுத்து)|குத்தகை நில", whole, re.I)
    if tenant and "owns_farmland" not in f and not re.search(r"\bown\b|சொந்த", whole, re.I):
        f["owns_farmland"] = False
        f.setdefault("farms_land", True)

    # When the land came into their name
    if re.search(land, whole, re.I) and f.get("owns_farmland") is not False and "land_acquired" not in f:
        inherited = re.search(r"\binherit\w*|\bheir\b|\b(?:came|passed|transferred|changed) (?:in)?to (?:me|my name)|\bgot (?:it|the land) (?:when|after)|\bafter (?:my )?(?:father|mother|husband|grandfather)'?s? (?:death|died)|"
                              r"வாரிசு|(?:இறந்|காலமா)\S*\s.*(?:என் பெயருக்கு|பெயருக்கு மாற|கிடைத்த|வந்த)|பூர்வீக", whole, re.I)
        bought = re.search(r"\b(?:bought|purchased|gifted)\b|வாங்கி|தானமாக|பரிசாக", whole, re.I)
        held = re.search(rf"\b(?:for|over|past|last)\b[^,]{{0,20}}?{N}\s*years?\b(?!\s*(?:old|ago))|{N}\s*(?:வருட|ஆண்டு)\S*(?:ங்களாக|களாக|மாக)", whole, re.I)
        back = years_back(whole, today)
        gone = back if inherited or bought else back if back is not None and re.search(r"\bsince\b|முதல்|இருந்து|\bmy (?:own )?name\b|என் பெயர", whole, re.I) else None
        if gone is not None:
            before = today.year - gone < 2019 or bool(re.search(r"\bjan(?:uary)?,? 2019", whole, re.I))
            value = "before_feb_2019" if before else "inherited_later" if inherited else "bought_later" if bought else None
            if value:
                f["land_acquired"] = value
                f.setdefault("owns_farmland", True)
        elif held and today.year - float(held[1] or held[2]) < 2019 and re.search(r"\b(?:own|owned|had|have|my name)\b|சொந்த|பெயரில்", whole, re.I):
            f["land_acquired"] = "before_feb_2019"
            f.setdefault("owns_farmland", True)


_NOBODY = (
    ("pays_income_tax", r"\btax|வரி", False), ("family_government_job", r"\b(?:government|govt)\b(?! pension)|அரசு(?!\S* ?(?:ஓய்வூதிய|கடன))", False),
    ("family_monthly_pension", r"\bpension(?:ers?|s)?\b(?! scheme)|ஓய்வூதிய(?!த் ?திட்ட)", 0),
    ("family_public_office", r"\b(?:elected|public office|politician|mla|mp|mayor|minister|constitutional)\b|பதவி|அமைச்சர|எம்\.?எல்\.?ஏ", False),
    ("family_registered_professional", r"\b(?:professionals?|doctors?|lawyers?|advocates?|engineers?|chartered|a profession)\b|மருத்துவர|வழக்கறிஞர|டாக்டர|வக்கீல", False),
    ("family_member_in_vishwakarma", r"vishwakarma|வி(?:ஸ்|ஷ்)வகர்மா", False), ("family_owns_car", r"\bcar\b|\bfour[- ]wheeler|கார(?=ோ|்|ும்)|நான்கு ?சக்கர", False),
)


def _nobody(text: str, f: dict) -> None:
    """ "None of us is a taxpayer, government employee or pensioner": one denial over a whole list."""
    for s in re.split(r"(?<!\bno)[.!?]\s+|\n", text):
        en = re.search(r"\b(?:none of (?:us|them|my family)|no one|nobody|no member|neither of us)\b(.*)", s, re.I)
        ta = re.search(r"யாரும்|யாருக்கும்", s) and re.search(r"இல்லை|வில்லை|தில்லை|கிடையாது", s)
        said = en[1] if en else s if ta else None
        if not said or "?" in s or re.search(r"\b(?:except|but|other than)\b|தவிர|ஆனால்", said, re.I):
            continue
        for field, pattern, value in _NOBODY:
            if field == "family_member_in_vishwakarma" and re.search(r"\bnot? (?:else )?(?:told|know)", said):
                continue
            if re.search(pattern, said, re.I):
                f.setdefault(field, value)


def _exclusions(clauses, f) -> None:
    put = f.setdefault
    for c in clauses:
        if c.has(_EXCLUSIONS):
            for k in ("family_government_job", "pays_income_tax", "family_public_office", "family_registered_professional", "in_other_pension_scheme",
                      "other_marriage_assistance", "family_owns_car", "electricity_over_3600_units", "family_government_or_elected", "gst_business_over_50_lakh"):
                put(k, False)
            put("family_monthly_pension", 0)
        if c.subject not in _SPOUSES or c.negative:
            continue
        if c.has(r"\b(?:practi[sc]ing|registered)\b[^,]*\b(?:doctor|dentist|engineer|lawyer|advocate|accountant|architect)\b|\b(?:is|am|as) an? (?:\w+ )?(?:doctor|dentist|lawyer|advocate|chartered accountant|architect)\b|"
                 r"(?:டாக்டர|மருத்துவர|வக்கீல|வழக்கறிஞர)\S* (?:பிராக்டீஸ்|தொழில்)|(?:மருத்துவராக|வழக்கறிஞராக|டாக்டராக|வக்கீலாக|ஆடிட்டராக)|(?:மருத்துவர்|வழக்கறிஞர்|டாக்டர்|வக்கீல்)\s*$"):
            put("family_registered_professional", True)
        if c.has(r"\b(?:teacher|teaches|nurse|clerk|officer|driver|conductor|doctor|works?|working|employed|job) (?:in|at|for|with) (?:a |an |the )?(?:\w+ )?(?:government|govt|railways?|police|army|collectorate|collector's office|taluk office|electricity board)\b|"
                 r"\b(?:policeman|police constable|constable|soldier|army man|village administrative officer|vao)\b|அரசு (?:மருத்துவமனை|அலுவலக|பேருந்து|பள்ளி|கல்லூரி)\S* (?:\S+ )?(?:வேலை|பணி|ஆசிரிய|செவிலிய)|தாசில்தார்|கலெக்டர்|கிராம நிர்வாக அலுவலர்|(?:ரயில்வே|காவல்துறை|ராணுவ|மின்வாரிய|மின்சார வாரிய)\S*") \
                and not c.has(r"\bclass (?:iv|4)\b|\bgroup d\b|நான்காம் ?நிலை"):
            put("family_government_job", True)
    if any(c.has(r"\bclass (?:iv|4)\b|\bgroup d\b|\bmulti[- ]?tasking|நான்காம் ?நிலை") and not c.negative for c in clauses):
        # Class IV staff and pensioners are exempt from both exclusions, whatever the pension.
        f["family_government_job"] = False
        f["family_monthly_pension"] = 0


def _work(clauses, whole, f, today) -> None:
    put = f.setdefault
    for c in clauses:
        if c.has(r"\b(?:ready|willing|happy|prepared|able|want|volunteer\w*)\b[^,]*\b(?:manual|physical|unskilled|labou?r|coolie|any (?:\w+ )*work|earth ?work|hard work)\b|"
                 r"(?:உடல் ?உழைப்பு|கூலி|மண்|எந்த|கடின)\S*\s*(?:\S+\s+)?வேலை\S*.*(?:தயார்|செய்வே|செய்ய முடியும்|விருப்ப)|வேலை(?:க்கு|க்குத்| செய்ய| செய்யத்)\s*தயார்|மண்(?:ணு)? ?வேலை.*செய்|\b(?:can|could) (?:lift|dig|carry|do (?:heavy|hard|manual|physical|coolie))\b"):
            put("will_do_manual_work", not c.negative)
        if c.mine and not c.negative:
            if c.has(_MORE_TRADES):
                put("traditional_trade", True)
            elif c.has(_NOT_A_TRADE):
                put("traditional_trade", False)
            if c.has(r"\bwork(?:ing)? for myself\b|\bon my own\b|\b(?:my|own|run|runs|have|with) (?:an? |my )?(?:\w+ ){0,3}(?:shop|business|workshop|stall|salon|small unit)\b|\b(?:from|at) (?:my )?home\b|\bmy own (?:small |little )?work\b|\bfreelanc|\bunorgani[sz]ed\b|"
                     r"சுயமாக|சொந்தமாக(?:த்|க்)? ?(?:தொழில்|கடை|வேலை|தைய|செய்)|கடை (?:வைத்|நடத்)|பட்டறை (?:வைத்|நடத்)|வீட்டிலிருந்தே|அமைப்பு ?சாரா"):
                put("self_employed", True)
            if c.has(r"\b(?:work|works|working|employed|job) (?:in|at|for|with) an? (?:\w+ )*(?:company|factory|firm|mill|office|shop|bank)|\bsalaried\b|(?:நிறுவனத்தில்|தொழிற்சாலையில்|கம்பெனியில்|மில்லில்)"):
                put("unemployed", False)
        if c.mine and (c.has(r"\b(?:out of work|not working|lost my job|jobless|unemployed)\b") and not c.has(r"\bnot unemployed") or c.negative and c.has(r"\b(?:have|got|any|no) (?:a |any )?(?:job|work|employment)\b|வேலைக்குப் ?போக|வேலை (?:எதுவும் |எதுவுமே )?இல்ல|வேலை செய்ய")) \
                and not c.has(r"\bgovernment|அரசு|கூலி வேலை"):
            put("unemployed", True)
        if c.has(_LOAN) and c.subject in _SPOUSES and not c.has(r"\b(?:crop|home|house|housing|gold|education|bike|car)\b|பயிர்|வீட்டு|நகை|தங்க|கல்வி"):
            if c.negative:
                put("similar_loan_last_5_years", False)
            elif c.has(_LOAN_KIND):
                back = years_back(c.text, today)
                if back is None:
                    back = years_back(whole, today) if len(re.findall(r"\bago\b|\b20\d\d\b|முன்", whole)) == 1 else None
                if back is not None:
                    put("similar_loan_last_5_years", back <= 5)
        other = r"\b(?:no one|nobody|none)(?: else)? (?:in|of) (?:my|our|the) (?:family|house|household|home)|குடும்பத்தில் (?:வேறு )?யாரும்|வீட்டில் (?:வேறு )?யாரும்"
        if c.has(other) and (c.has(r"\bvishwakarma\b|வி(?:ஸ்|ஷ்)வகர்மா") or c.has(r"\belse\b|வேறு யாரும்") and re.search(r"vishwakarma|வி(?:ஸ்|ஷ்)வகர்மா", whole, re.I)
                             or c.has(r"\belse\b[^,]*\b(?:gets?|has|have|got|receives?|joined|taken|applied|registered|benefit\w*|using)\b|வேறு யாரும்[^,]*(?:பெற|சேர|வாங்க|பயன்)")):
            put("family_member_in_vishwakarma", False)
    if "age" not in f and "course" not in f and (m := re.search(r"\bmy (?:son|brother|sister|uncle|aunt) is (\d\d)\b(?! ?%)(?!.*\b(?:school|class|college|stud\w+)\b)|\bmy daughter is (\d\d)\b.*\b(?:work|job|join|earn)|(?:மகனுக்கு|தம்பிக்கு|அண்ணனுக்கு|அக்காவுக்கு|தங்கைக்கு) (\d\d) வயது(?!.*(?:பள்ளி|கல்லூரி|வகுப்))|மகளுக்கு (\d\d) வயது.*(?:வேலை|சேர)", whole, re.I)):
        f["age"] = int(next(x for x in m.groups() if x))
    if f.get("family_government_job") is None:
        for c in clauses:
            if c.negative and c.has(r"\b(?:no one|nobody|none|family|we|house|home)\b|யாரும்|குடும்ப") and c.has(r"\bgovernment (?:service|job|work|post|employ\w+|servant)|\bgovt (?:service|job)|அரசு(?:ப்)? ?(?:பணி|வேலை|ஊழிய)"):
                f["family_government_job"] = False


_GIRL = r"\bdaughters?\b|\bgirls?\b|மகள்|மகளு|பெண் ?குழந்தை|பெண்கள்|பொண்ணு|பெண் பிள்ளை"
_EXPECTING = r"\b(?:i am|i'm|she is|she's|wife is) expecting\b(?! to)|\bpregnant\b|\bexpecting\b(?! to)|\b(?:child|baby|third one|second one|first one|one) on the way\b|\bexpectant\b|கர்ப்ப|மாசமாக|முழுகாம"
_BABY = r"\b(?:baby|child|newborn|infant|son|daughter|boy|girl|delivery|birth|delivered)\b|குழந்தை|பிரசவ|மகன்|மகள்"


def _other_work(f: dict, whole: str) -> None:
    """Someone who names other work, and no farming, is not a farm worker."""
    if not any(k in f for k in ("farm_worker_type", "farms_land", "owns_farmland", "land_acres", "farmer")) and (
            f.get("traditional_trade") is False or re.search(r"\b(?:run|own|have) an? (?:\w+ ){0,2}(?:shop|store|hotel|salon|business)\b|கடை (?:வைத்|நடத்)", whole, re.I)):
        f["farm_worker_type"] = "none"


def _children(clauses, whole, text, f, today) -> None:
    put = f.setdefault
    maternity = re.search(r"\bpregnan|\b(?:i am|i'm|she is|she's|wife is) expecting\b(?! to)|\bmaternity|\bmatru|\bpmmvy|\bmrmbs|\bmuth?ulakshmi|கர்ப்ப|மகப்பேறு|மாத்ரு|முத்துலட்சுமி|பிரசவ", text, re.I)
    pregnant = f.get("pregnant_or_new_mother") is True

    # How old is the baby? The central scheme counts 270 days from the birth.
    if m := re.search(rf"{N}[- ]?(day|week|month)s?[- ](?:old|ago|back)|{N}\s*(நாள்|நாட்க|வார|மாத)\S*\s*(?:ஆகிறது|ஆகிவிட்டது|ஆன|முன்|குழந்தை|வயது)|குழந்தைக்கு\s*(?:இப்போது\s*)?(?=\d+\s*(?:நாள்|வார|மாத))(?:{N}\s*(நாள்|நாட்க|வார|மாத))|(?:பிறந்து|பிரசவமாகி|பிரசவம் ஆகி)\s*{N}\s*(நாள்|நாட்க|வார|மாத)", whole, re.I):
        n = float(m[1] or m[3] or m[5] or m[7])
        unit = (m[2] or m[4] or m[6] or m[8]).lower()
        days = n * (30.4 if unit in ("month", "மாத") else 7 if unit in ("week", "வார") else 1)
        clause = next((c for c in clauses if m[0] in c.text), None)
        about_baby = re.search(_BABY, whole, re.I) and not re.search(r"\bpregnan|கர்ப்ப", m[0], re.I)
        if about_baby and clause and not clause.has(r"\b(?:husband|wedding|married|loan)\b|திருமண|கணவ"):
            if maternity:
                f["pregnant_or_new_mother"] = days <= 270
                f.setdefault("gender", "female")
            if re.search(_GIRL, whole, re.I):
                f.setdefault("youngest_daughter_age", int(days // 365))
                if clause.has(_GIRL):
                    f["youngest_daughter_age"] = min(f["youngest_daughter_age"], int(days // 365))
    elif maternity and (m := re.search(rf"\b(?:baby|child|son|daughter|boy|girl)\b[^,]*?\b(?:is|turned|now)\b[^,]*?{N}(?: years? old)?\s*$|{N}[- ]years?[- ]old (?:baby|child|son|daughter)|குழந்தைக்கு\s*(?:இப்போது\s*)?{N}\s*வயது", whole, re.I)) \
            and not re.search(r"\bpregnant\b|கர்ப்ப", whole, re.I):
        f["pregnant_or_new_mother"] = False
    elif maternity and re.search(rf"\b(?:gave birth|delivered|was born|had (?:a|my) baby)\b[^,]*(?:last year|{N} years? ago)", whole, re.I):
        f["pregnant_or_new_mother"] = False

    if maternity and "pregnant_or_new_mother" not in f and re.search(_EXPECTING, whole, re.I):
        f.update(pregnant_or_new_mother=True, gender="female")
    elif re.search(r"\bexpecting (?:my|our|a|her) (?:\w+ )?(?:baby|child)\b", whole, re.I):
        f.update(pregnant_or_new_mother=True, gender="female")
    pregnant = pregnant or f.get("pregnant_or_new_mother") is True
    if maternity or pregnant:
        if re.search(r"\bmy (?:\w+ )?baby\b|\bi (?:gave birth|delivered|had a baby)\b|\bmy (?:first|second|third) (?:child|delivery)\b|எனக்கு\S*\s.*குழந்தை பிறந்", whole, re.I):
            put("gender", "female")
        for n, p in ((3, r"\bthird one\b|\b(?:with|on|expecting) (?:my|our) (?:third|3rd|fourth|4th)\b|\b(?:third|3rd|fourth|4th) (?:\w+ )?(?:child|baby|pregnancy|delivery|time|girl|boy)|(?:மூன்றாவது?ா?க?(?:ப்|த்|க்)?|3-?வதா?க?(?:ப்|த்|க்)?|நான்காவது?ா?க?) (?:\S+ )?(?:குழந்தை|பிரசவ|முறை|கர்ப்ப)"),
                     (2, r"\b(?:with|on|expecting) (?:my|our) (?:second|2nd)\b|\b(?:second|2nd) (?:\w+ )?(?:child|baby|pregnancy|delivery|time|girl|boy)|(?:இரண்டாவது?ா?க?(?:ப்|த்|க்)?|2-?வதா?க?(?:ப்|த்|க்)?|இரண்டாம்) (?:\S+ )?(?:குழந்தை|பிரசவ|முறை|கர்ப்ப)"),
                     (1, r"\b(?:with|on|expecting) (?:my|our) (?:first|1st)\b|\bfirst (?:\w+ )?(?:child|baby|pregnancy|delivery|time|girl|boy)|(?:முதல்|முதலாவது|முதன்) ?(?:\S+ )?(?:குழந்தை|பிரசவ|முறை|தடவை|கர்ப்ப)")):
            if re.search(p, whole, re.I):
                put("birth_order", n)
                break
        if "birth_order" not in f and re.search(r"\bpregnant\b|\bexpecting\b|கர்ப்ப", whole, re.I):
            if m := re.search(rf"\b(?:already )?(?:have|has|with) (?:an? |{N} |one |two )?(?:\w+ )?(son|daughter|boy|girl|child|children|kids|sons|daughters)\b", whole, re.I):
                n = int(float(m[1])) if m[1] else 2 if re.search(r"\btwo\b", m[0], re.I) else 1
                f["birth_order"] = n + 1
            elif m := re.search(r"ஏற்கெனவே\s*(?:(\d)|ஒரு|இரண்டு)?\s*\S*\s*(?:குழந்தை|மகன்|மகள்)", whole):
                f["birth_order"] = (int(m[1]) if m[1] else 2 if "இரண்டு" in m[0] else 1) + 1
        if m := re.search(r"\b(?:baby|child|newborn|one|she|it) (?:is|was) an? (girl|boy)\b|\b(?:a|baby|newborn) (girl|boy)\b(?! school)|குழந்தை (பெண்|ஆண்)|(பெண்|ஆண்) குழந்தை(?:தான்| பிறந்| என்)", whole, re.I):
            sex = next(g for g in m.groups() if g).lower()
            put("new_child_is_girl", sex in ("girl", "பெண்"))

    # Daughters and sons
    if re.search(_GIRL, whole, re.I):
        if re.search(r"\bonly (?:one |1 )?(?:child|daughter|girl)|\b(?:single|only) girl child|ஒரே (?:ஒரு |1 )?(?:மகள்|பெண்|பொண்ணு|குழந்தை)|(?<!\d)1 பெண் குழந்தை மட்டு", whole, re.I):
            put("daughters", 1)
        if re.search(r"\bonly (?:one |1 )?child\b|\bno (?:other (?:child|children|kids)|sons?|boys?|male child\w*)\b|\bdo(?:n't| not) have (?:any )?(?:sons?|boys?|other child\w*)\b|ஒரே (?:ஒரு |1 )?குழந்தை|வேறு குழந்தை\S* இல்ல|(?:ஆண் குழந்தை|மகன்|பையன்)\S* (?:யாரும் |எதுவும் )?(?:இல்ல|கிடையாது)", whole, re.I):
            f["sons"] = 0
        elif re.search(r"\b(?:have|has|and|also) (?:an?|one|1) (?:\w+ )?(?:son|boy)\b|(?:ஒரு|1) (?:மகனும்|மகன்|பையன்|பையனும்|ஆண் குழந்தை)", whole, re.I):
            put("sons", 1)
        ages = re.search(rf"(?:daughters?|girls?)[^,]*?\b(?:aged|are|ages)\s*{N}\s*(?:,|and|&)\s*(?:, )?{N}", re.sub(r" , ", " and ", whole), re.I)
        if f.get("age") is not None and f["age"] < 18 and "youngest_daughter_age" not in f and f.get("daughters") and not re.search(r"\bI am\b|எனக்கு", whole):
            f["youngest_daughter_age"] = f.pop("age")
        if m := re.search(rf"\btwin (?:girls|daughters)\b.{{0,20}}?{N}", whole, re.I):
            f["youngest_daughter_age"] = int(float(m[1]))
            f.pop("age", None)
        if m := re.search(rf"(?:சின்னவ|இளையவ|சிறியவ)[{T}]*க்கு\s*(?:வயது\s*)?(\d+)", whole):
            f["youngest_daughter_age"] = int(m[1])
        if ages:
            f["youngest_daughter_age"] = int(min(float(ages[1]), float(ages[2])))
        if "youngest_daughter_age" not in f and (m := re.search(r"(?:daughter|girl)[^,]*\bborn in (20\d\d)|(20\d\d)-?(?:ல்|இல்) பிறந்த (?:மகள்|பெண்)", whole, re.I)):
            f["youngest_daughter_age"] = today.year - int(m[1] or m[2])
        if "youngest_daughter_age" not in f and (m := re.search(rf"\b(?:daughter|girl)\b[^,]{{0,25}}\baged? {N}(?! ?(?:%|lakh))", whole, re.I)):
            f["youngest_daughter_age"] = int(float(m[1]))
        if "youngest_daughter_age" not in f and re.search(r"\bnewborn (?:baby )?(?:girl|daughter)|\bdaughter was (?:just )?born (?:this|last) (?:month|week)|இப்போதுதான் பிறந்த (?:பெண்|மகள்)", whole, re.I):
            f["youngest_daughter_age"] = 0
        if re.search(r"sukanya|selvamagal|செல்வமகள்|சுகன்யா", text, re.I):
            _accounts(whole, f)

    # Sterilisation, and the parent's age then
    for c in clauses:
        if c.has(r"\bsterili[sz]|\bfamily planning|\btubectomy|\bvasectomy|குடும்பக் ?கட்டுப்பா|கருத்தடை"):
            m = re.search(rf"\bat (?:the )?(?:age (?:of )?)?(\d\d)\b|\bwhen (?:\w+ )+(?:was|were) (\d\d)|(\d\d) வயதி", whole)
            if c.negative:
                f["parent_sterilised_before_49"] = False
            elif m:
                f["parent_sterilised_before_49"] = int(m[1] or m[2] or m[3]) < 49
            elif f.get("age") and f["age"] < 49:
                f["parent_sterilised_before_49"] = True
    if re.search(r"\btamil ?nadu\b|தமிழ்நாட|தமிழக|\bhere\b|இங்கே", whole, re.I):
        if m := re.search(rf"\b(?:for|over|past|last|since)\b[^,]{{0,25}}?{N}\s*years|{N}\s*(?:வருட|ஆண்டு)\S*", whole, re.I):
            if re.search(r"\bliv(?:e|ed|ing)\b|\breside|\bsettled|\bdomicil|வசி|குடியிரு|வாழ்|இருக்கிறோம்|இருக்கிறேன்", whole, re.I):
                put("tn_domicile_10_years", float(m[1] or m[2]) >= 10)
        if re.search(r"\bborn (?:and (?:brought up|raised|grew up) )?in tamil|\bnatives? of tamil|\bgenerations\b|\balways lived|தலைமுறை|பிறந்து வளர்ந்|பரம்பரை", whole, re.I):
            put("tn_domicile_10_years", True)


def _accounts(whole, f) -> None:
    account = r"(?:\baccounts?\b|கணக்கு)"
    if re.search(rf"\b(?:no|not|never|neither|without|hasn't|haven't|don't|doesn't)\b[^,]*{account}|\bfirst account\b|கணக்கு\S*\s*(?:இப்போது வரை |இதுவரை |எதுவும் |இன்னும் |ஏதும் |எதுவுமே )*(?:இல்ல|தொடங்கவில்லை|திறக்கவில்லை|கிடையாது)|முதல் கணக்கு", whole, re.I):
        f["sukanya_accounts_in_family"] = 0
    elif re.search(rf"\b(?:both|two|2|twins)\b.{{0,60}}?{account}|(?:இரண்டு|2|இருவர்|இரு )\S*[^,]*கணக்கு\S*.*(?:உள்ள|இருக்|தொடங்கி|உண்டு)|\b(?:two|2) accounts\b", whole, re.I):
        f["sukanya_accounts_in_family"] = 2
    elif re.search(rf"\b(?:elder|eldest|older|first|one|1|other|big)\b[^,]*\b(?:already )?(?:has|have|holds|opened|got)\b[^,]*{account}|(?:மூத்த|முதல்|பெரிய|1|ஒரு)\S* ?(?:மகள்|பெண்|பொண்ணு|குழந்தை)?[^,]*கணக்கு\S*.*(?:உள்ள|இருக்|தொடங்கி|உண்டு)", whole, re.I):
        f["sukanya_accounts_in_family"] = 1


def _study(clauses, whole, f) -> None:
    put = f.setdefault
    if re.search(r"\brte\b|\bright to education\b|ஆர்\.?டி\.?இ|கல்வி உரிமை", whole, re.I) and re.search(r"\b9(?:th)?\b.*12.*\b(?:government|govt)|\b(?:government|govt)\b.*\b9(?:th)?\b.*12|9.*12.*அரசு|அரசு.*9.*12", whole, re.I):
        f["school_6_to_12"] = "private_rte_then_government"
    schools = (("aided", r"\baided\b|உதவி ?பெறும்"), ("private", r"\bprivate\b|\bmatriculation school|தனியார்|மெட்ரிக்"), ("government", r"\b(?:government|govt|panchayat|corporation|municipal)\b|அரசு|மாநகராட்சி"))
    end = "12" if f.get("course") != "iti" else "(?:8|9|10|12)"
    span = rf"\b6(?:th)?\s*(?:to|-|–|till|until|through|and)\s*(?:class |std |standard )?{end}|6\S*\s*(?:வகுப்பு\S*)?\s*(?:முதல்|இருந்து|-|–)\s*{end}|" \
           r"\b(?:all|whole|entire|full) (?:of )?(?:my |his |her |the )?(?:school\w*|classes)|\bthroughout (?:my |his |her )?school|பள்ளிப் படிப்பு முழுவதும்|முழுப் பள்ளிப் ?படிப்பு|படிப்பு முழுவதும்"
    for k, c in enumerate(clauses):
        if c.has(span) and "school_6_to_12" not in f:
            near = " ".join(x.text for x in clauses[k:k + 2])
            for place in (c.text, near):
                kind = next((v for v, p in schools if re.search(rf"(?=.*(?:school|பள்ளி)).*(?:{p})", place, re.I)), None)
                if kind:
                    f["school_6_to_12"] = kind
                    break
        if c.has(r"\b7th\b|\bclass 7\b|\b7th (?:class|std)|7\s*-?\s*(?:ஆம்|ம்|வது)?\s*வகுப்") and (m := c.has(rf"{N}\s*(?:%|percent|per cent|marks|சதவீத|சதவிகித|மதிப்பெண்)")):
            put("class_7_marks", float(m[1]))
        if not c.negative and c.has(r"\brecogni[sz]ed\b|அங்கீகரிக்க|அங்கீகாரம் பெற்ற") and c.has(r"\bcollege|\binstitut|\buniversity|\bpolytechnic|\biti\b|கல்லூரி|நிறுவன|பல்கலை|பாலிடெக்னிக்"):
            put("recognised_tn_college", True)
        elif c.has(r"\bunrecogni[sz]ed\b|அங்கீகாரம் (?:இல்லாத|இல்லை|பெறாத)") or c.negative and c.has(r"\brecogni[sz]ed\b"):
            f["recognised_tn_college"] = False
        if c.has(r"\b(?:regular|full[- ]time) (?:\w+ )?(?:college|course|degree|student)"):
            put("distance_course", False)
        if c.has(r"\bcorrespondence\b|\bdistance\b[^,]*\b(?:education|course|mode|learning|university)|\bby distance\b|அஞ்சல் ?வழி|தொலை(?:தூர|நிலை)"):
            put("distance_course", not c.negative)
    # "Private to Class 8, then government": it counts only for a Right to Education seat, so the app has to ask.
    if f.get("school_6_to_12") == "private" and re.search(r"(?:\bto|\btill|\buntil|\bup to) (?:class )?8|8-ம் வகுப்பு வரை", whole, re.I) and re.search(r"\b(?:government|govt)\b|அரசு", whole, re.I):
        del f["school_6_to_12"]
    if f.get("course") in ("diploma", "degree_3_year", "professional_degree", "postgraduate", "phd") and "institution" in f and not re.search(r"\bcolleges?\b|\buniversity\b|\bpolytechnic\b|\binstitut|\biti\b|கல்லூரி|பல்கலை|பாலிடெக்னிக்|நிறுவன", whole, re.I):
        del f["institution"]  # that was the school, not the college
    # Class 11 and 12 in a private school break the years in a government school.
    past = [c for c in clauses if c.has(r"\bstudied\b|\bschool(?:ing|ed)?\b|\bclass(?:es)?\b|படித்|வகுப்") and not c.has(r"\bcollege\b|கல்லூரி")]
    if "school_6_to_12" not in f and any(c.has(r"\bprivate\b|தனியார்") and c.has(r"\b(?:11|12|9|10|6|7)(?:th)?\b") for c in past) and any(c.has(r"\b(?:government|govt)\b|அரசு") for c in past):
        f["school_6_to_12"] = "private"
    if f.get("course") == "iti" and "school_6_to_12" not in f and any(c.has(r"\b(?:government|govt) (?:\w+ )?school|அரசு(?:ப்)? ?(?:\S+ )?பள்ளி") and c.has(r"\b(?:8|9|10)(?:th)?\b|(?:8|9|10)-ம்") for c in clauses):
        f["school_6_to_12"] = "government"
        put("first_higher_course", True)
    degree = r"(?:b\.?a|b\.?sc|b\.?com|bca|bba|b\.?tech|(?-i:BE)|degree|diploma|iti|பட்டம்|பட்டப் ?படிப்பு|இளங்கலை|இளநிலை|டிப்ளமோ|டிப்ளோமா|ஐடிஐ|பாலிடெக்னிக்)"
    if re.search(rf"\b(?:finished|completed|passed|already (?:have|did|hold|finished|completed)|after|did) (?:my |an? |the |one )?(?:\w+ )?{degree}(?![a-z])|\b(?:second|another) (?:degree|course|diploma)|{degree}\S*\s*(?:படிப்பை |படிப்பு )?(?:முடித்|படித்து முடி)|"
                 r"(?:இரண்டாவது|2-?வது|வேறு) (?:பட்ட|படிப்பு|டிப்ளமோ)", whole, re.I) and re.search(r"\b(?:now|joined|joining|doing|studying|pursuing|taking)\b|இப்போது|சேர்ந்|சேர்கி|படிக்கி", whole, re.I):
        f["first_higher_course"] = False
    elif re.search(r"\bfirst (?:year )?(?:degree|course|college course|higher)|\b(?:straight |right |just )?(?:after|finished|completed|passed) (?:my )?(?:class 12|12th|plus two|\+2|school)\b[^.]*\b(?:joined|joining|doing|studying|now)|"
                   r"முதல் (?:பட்ட|உயர்|டிப்ளமோ|கல்லூரிப்)|(?:12|பிளஸ் ?டூ|\+2)\S*\s*(?:வகுப்பு )?முடித்து", whole, re.I):
        put("first_higher_course", True)
    if f.get("course") in (None, "other") and (m := re.search(r"\b(?:now|is|am|a|in) (?:an? )?(?:\w+ ){0,3}?class (\d{1,2})(?: \w+)? (?:student|now)\b|\b(?:now|currently) (?:\w+ ){0,3}class (\d{1,2})\b|(?:இப்போது|தற்போது) (\d{1,2})\s*-?(?:ஆம்|ம்|வது)?\s*வகுப்", whole, re.I)):
        n = int(m[1] or m[2] or m[3])
        if 6 <= n <= 12:
            f["course"] = "class_8" if n == 8 else "class_9_to_10" if n in (9, 10) else "class_11_12" if n > 10 else "other"
    for c in clauses:
        if c.mine and c.has(r"\b(?:i am|i'm) (?:an? )?(?:\w+ ){0,4}girl\b|\bgirl student|மாணவி"):
            put("gender", "female")
        elif c.mine and c.has(r"\b(?:i am|i'm) (?:an? )?(?:\w+ ){0,4}boy\b|\bboy student|மாணவன்"):
            put("gender", "male")
    if f.get("course") and "institution" not in f and re.search(r"\b(?:state|central|anna|madras|bharathiar|government) university\b|அரசுப் ?பல்கலை", whole, re.I):
        f["institution"] = "government"


def _support(clauses, whole, text, f, money) -> None:
    put = f.setdefault
    for c in clauses:
        if c.has(r"\b(?:no one|nobody|no family|no relatives?|none)\b[^,]*\b(?:support|look after|care|help|depend|with me)|\bno (?:family |other )?(?:support|income|means)\b|\bwithout (?:any )?(?:support|income|help)\b|\bdestitute\b|\borphan|"
                 r"(?:யாரும்|யாருமே|எவரும்|ஆளில்ல|ஆள்|ஆளும்)\s*(?:\S+\s+)?(?:இல்ல|கிடையாது)|(?:பார்த்து|கவனித்து)க் ?கொள்ள[^,]*(?:இல்ல|கிடையாது)|(?:ஆதரவு|ஆதரவும்|துணை|துணையும்|வருமானம்|வருமானமும்|உதவி|உதவியும்)(?: யாரும்| எதுவும்| என்று)*\s*(?:இல்ல|கிடையாது)|ஆதரவற்ற|அனாதை|நிர்க்கதி") \
                and not c.has(r"\bnot destitute|\btax|\bpension|\bgovernment|\bjob\b|வரி|ஓய்வூதிய|அரசு|வேலை|பள்ளி|கல்லூரி|விஸ்வகர்மா|திட்ட|நிலம்|மருத்துவர|வழக்கறிஞர|டாக்டர|பதவி|கணக்கு|கடன|குழந்தை"):
            put("destitute", True)
        elif (not c.negative or c.has(r"\bnot destitute")) and c.has(r"\b(?:sons?|daughters?|children|family|brothers?|husband) (?:\w+ )?(?:supports?|looks? after|takes? (?:good )?care of|(?:sends?|gives?) (?:me )?money)\b|\bnot destitute\b|\b(?:regular|steady|good) (?:income|salary|pension)\b|"
                                      r"(?:மகன்|மகள்|பிள்ளைகள்|குடும்பத்தினர்)\S*\s+(?:\S+\s+)?(?:கவனித்துக்|பார்த்துக்|பணம் அனுப்ப|ஆதரவாக)|நிரந்தர வருமானம் (?:உள்ள|இருக்)"):
            put("destitute", False)
        # Assets
        own = r"\b(?:house|home|plot|site|building|flat|property|assets?|land)\b|வீடு|வீட்டு|மனை|நில|சொத்து|கட்டட"
        if c.has(own):
            free = c.has(r"\bfree (?:government )?house|\bgiven by the government|\bgovernment gave|இலவச|அரசு (?:கொடுத்த|தந்த|வழங்கிய)")
            worth = c.has(r"\b(?:worth|value[ds]?|costs?|assets?|property)\b|மதிப்பு|பெறுமான|சொத்து|(?:லட்சத்துக்கு|ஆயிரத்துக்கு|ரூபாய்க்கு)")
            if worth and not free and (v := money(re.sub(rf"{N}\s*(?:acres?|cents?|ஏக்கர்|சென்ட்|years?|வயது)\S*", " ", c.text, flags=re.I))) and v >= 1000:
                put("fixed_assets", v)
            elif c.negative and c.has(r"\bno (?:\w+ )?(?:property|assets?|house)\b|\b(?:not|n't) (?:own|have) (?:any(?:thing)?|a house)|சொத்து\S*\s*(?:எதுவும் |எதுவுமே |ஒன்றும் |ஏதும் )?(?:இல்ல|கிடையாது)"):
                put("fixed_assets", 0)
        if c.has(r"\bown nothing\b|\bhave nothing\b"):
            put("fixed_assets", 0)
        if c.has(r"\b(?:never got married|never married|not married|spinster|single woman|i am single|stayed single)\b|(?:திருமண|கல்யாண)\S*\s*(?:செய்து ?கொள்ள|பண்ணிக்க|செய்ய|ஆக)(?:வில்லை|வே இல்லை|ாத|ாமல்|ல\b)"):
            if f.get("marital_status") in (None, "married"):
                f["marital_status"] = "unmarried"
        if c.has(r"\bhusband(?:'s)? (?:has |is |was )?(?:dead|died|expired|passed away|death|no more)|\bhusband (?:has )?passed\b|\blate husband|\bhusband\b[^,]*\b(?:died|passed away|death)\b|(?:கணவர்|கணவன்|வீட்டுக்காரர்)\S*\s+(?:\S+\s+){0,3}(?:இறந்|காலமா|தவறி|இறப்பு)|கணவ(?:ரை|னை) இழந்") and not c.has(r"\bmy (?:mother|sister|daughter)'s"):
            f["marital_status"], f["gender"] = "widowed", "female"
        if c.mine and not c.negative and c.has(r"\bremarried\b|\bmarried again\b|மறுமணம்|மீண்டும் திருமணம்"):
            f["marital_status"] = "married"
        elif c.has(r"\bwife (?:has )?(?:died|passed away|expired)|\blost my wife|மனைவி (?:\S+ )?(?:இறந்|காலமா)"):
            f["marital_status"], f["gender"] = "widowed", "male"
        elif c.has(r"\bhusband (?:has |had )?(?:walked out|ran away|went away|left|abandon|desert|gone)|\b(?:i am|i'm|been|got|living) separated|\bseparated from my husband|கணவ\S* (?:\S+ )?(?:பிரிந்து|கைவிட்|விட்டுவிட்டு|விட்டுப்|ஓடி)") and not c.negative:
            put("marital_status", "deserted")
            f["gender"] = "female"
        if c.has(rf"{N}\s*(?:%|percent|per cent|சதவீத|சதவிகித)") and "disability_percent" not in f and re.search(r"\bdisab|\bhandicap|\bblind|\bdeaf|\bpolio|ஊன|மாற்றுத் ?திறன|பார்வை|செவித்", text, re.I) and not c.has(r"\b(?:class|marks?|scored)\b|மதிப்பெண்|வகுப்"):
            f["disability_percent"] = int(float(c.has(rf"{N}\s*(?:%|percent|per cent|சதவீத|சதவிகித)")[1]))
    if f.get("marital_status") == "deserted" and "years_deserted" not in f:
        spans = re.findall(rf"{N}\s*(?:years?(?![- ]old)|வருட|ஆண்டு)", whole, re.I)
        months = re.findall(rf"{N}\s*(?:months?|மாத)", whole, re.I)
        if len(spans) == 1:
            f["years_deserted"] = float(spans[0])
        elif not spans and len(months) == 1:
            f["years_deserted"] = round(float(months[0]) / 12, 1)
    if f.get("own_annual_income"):
        f.setdefault("unemployed", False)


def _wedding(clauses, whole, text, f, money, today) -> None:
    put = f.setdefault
    event = r"\b(?:wedding|marriage|marry|married|marries|marrying)\b|திருமண|கல்யாண"
    everything = " , ".join([whole, text])
    if re.search(r"annan se+r|gold coin|அண்ணன் ?சீர்|தங்க நாணய", text, re.I):
        f.pop("marital_status", None)  # "my sister married last year" is about the wedding
    days = None
    for part in re.split(r"[.?!\n]", everything):
        if days is not None or not re.search(event, part, re.I):
            continue
        ago = re.search(r"\bago\b|\blast (?:week|month|year)|\bwas\b|\bover\b|\balready (?:married|took place)|\bgot married\b|\byesterday\b|\bmarried (?:last|in 20|\d)|(?:முன்பு|முன்னாடி|முடிந்|நடந்த|ஆகிவிட்ட|போன |கடந்த |நேற்று)", part, re.I)
        n = re.search(rf"{N}\s*(day|week|month|year|நாள்|நாட்க|வார|மாத|வருட|ஆண்டு)(?!s?[- ]old)", part, re.I)
        if n and not re.search(r"60 (?:days?|நாட்)", n[0]):
            unit = n[2].lower()
            days = float(n[1]) * (30 if unit in ("month", "மாத") else 7 if unit in ("week", "வார") else 365 if unit in ("year", "வருட", "ஆண்டு") else 1)
        elif re.search(r"\blast year\b|(?:போன|கடந்த) (?:வருட|ஆண்டு)", part, re.I):
            days = 365
        elif re.search(r"\b(?:last|next) month\b|(?:போன|கடந்த|அடுத்த) மாத", part, re.I):
            days = 30
        elif re.search(r"\b(?:last|next) week\b|(?:போன|கடந்த|அடுத்த) வார", part, re.I):
            days = 7
        elif re.search(r"\btomorrow\b|\byesterday\b|நாளை|நேற்று", part, re.I):
            days = 1
        elif m := _date(part, today):
            days, ago = abs((m - today).days), m < today
        if days is not None:
            days = -int(days) if ago else int(days)
    if days is not None and re.search(r"annan se+r|gold|சீர்|தங்க|\bgetting married|\bwedding|திருமண|கல்யாண", text, re.I):
        put("days_to_marriage", days)
        if days >= 0:
            put("getting_married", True)
    elif re.search(r"\b(?:getting|will get|going to get|about to get|to be) married\b|\bwedding (?:is )?(?:in|on|fixed|next|this|soon)|\bwill marry\b|\bengaged\b|(?:திருமண|கல்யாண)\S*\s*(?:\S+\s+)?(?:நடக்க|நிச்சய|வைத்திருக்|வரப்போ|உள்ளது|இருக்கிறது)", everything, re.I):
        put("getting_married", True)

    if "land_acres" not in f and (m := re.search(rf"{N}\s*(?:acres?|ஏக்கர்)\b", everything, re.I)):
        f["land_acres"] = float(m[1])
        if kind := re.search(r"\b(wet|nanjai)\b|நன்செய்|\b(dry|punjai)\b|புன்செய்", everything, re.I):
            put("land_type", "wet" if kind[1] or "நன்" in kind[0] else "dry")
    bride = re.search(r"\bbride(?: is|,)? (?:aged )?(\d\d)|\b(?:daughter|sister|she)\b[^,]{0,20}?\b(\d\d)\b(?! (?:days|lakh|acres))|(?:மணமகளுக்கு|மகளுக்கு|பெண்ணுக்கு|தங்கைக்கு)\s*(?:வயது )?(\d\d)", whole, re.I)
    groom = re.search(r"\b(?:bride)?groom(?: is|,)? (?:aged )?(\d\d)|(?:மணமகனுக்கு|மாப்பிள்ளைக்கு|மகனுக்கு)\s*(?:வயது )?(\d\d)", whole, re.I)
    b, g = (int(next(x for x in m.groups() if x)) if m else None for m in (bride, groom))
    if b is None and re.search(r"\bI am getting married|\bmy (?:own )?wedding\b|என் (?:திருமண|கல்யாண)|எனக்கு(?:த்)? (?:திருமண|கல்யாண)", everything, re.I) and f.get("gender") != "male":
        b = f.get("age")
    if b is None and g is not None and f.get("gender") != "male":
        b = f.get("age")
    if any(not c.negative and c.has(r"\b(?:father|dad|mother|mom|brother|sister|parents?)\b|அப்பா|அம்மா|அண்ணன்|தம்பி|அக்கா") and c.has(r"\b(?:government|govt)\b(?! hospital)|அரசு") and c.has(r"\b(?:teach\w*|works?|job|employee|driver|clerk|nurse|officer|staff|servant)\b|ஆசிரிய|வேலை|ஊழிய|ஓட்டுநர்|பணி") for c in clauses):
        put("family_government_or_elected", True)
    if f.get("family_government_job") is False and f.get("family_public_office") is False:
        put("family_government_or_elected", False)
    if b is not None and b < 18 or g is not None and g < 21:
        f["couple_of_legal_age"] = False
    elif b is not None and g is not None or re.search(r"\bboth\b[^,]*\b(?:above|over|older|legal|completed|21)\b|\blegal (?:marriage )?age\b|இருவருக்கும்[^,]*(?:வயது|21)|சட்டப்படி\S* (?:திருமண )?வயது", whole, re.I):
        put("couple_of_legal_age", True)
    for c in clauses:
        if c.has(r"\bration card|\bfamily card|ரேஷன் ?(?:அட்டை|கார்டு)|குடும்ப ?அட்டை") and c.has(r"\bname\b|\bis in\b|\bis on\b|\blisted\b|பெயர்"):
            put("bride_in_ration_card", not c.negative)
        if c.has(r"\b(?:car|four[- ]wheeler|suv|jeep)\b|(?<![\u0b80-\u0bff])கார்(?![\u0b80-\u0bff])|நான்கு ?சக்கர") and not c.has(r"\btaxi\b"):
            put("family_owns_car", not c.negative)
        if m := c.has(rf"{N}\s*(?:units?|யூனிட்)"):
            per_year = float(m[1]) * (12 if c.has(r"\bmonth|மாத") and not c.has(r"\btwo months|இரண்டு மாத") else 6 if c.has(r"\btwo months|\bbi-?month|இரண்டு மாத") else 1)
            if c.has(r"\bmonth|\byear|\bannual|மாத|ஆண்டு|வருட"):
                put("electricity_over_3600_units", per_year > 3600)
        if c.has(r"\b(?:marriage|wedding) (?:assistance|help|aid|benefit|scheme)|திருமண (?:உதவி|நிதி)") and c.has(r"\b(?:already|received|got|availed|taken|other|another|any)\b|ஏற்கெனவே|பெற்ற|வாங்கி|வேறு|பெறவில்லை"):
            put("other_marriage_assistance", not c.negative)
        if c.has(r"\bgst\b|\bturnover\b|ஜிஎஸ்டி|விற்றுமுதல்"):
            v = money(re.sub(r"gst", " ", c.text, flags=re.I))
            put("gst_business_over_50_lakh", bool(not c.negative and v and v > 5_000_000))
        if c.has(r"\b(?:municipal |ward |union )?councillor\b|\bpanchayat union chair|\belected\b|கவுன்சிலர்") and not c.has(r"\bvillage panchayat (?:ward )?(?:member|council)|\bvillage ward"):
            put("family_government_or_elected", not c.negative)


def _date(text: str, today: date) -> date | None:
    """A wedding date with its day and month; a month alone only if its first and last day are not needed."""
    names = "|".join(_MONTHS) + "|" + "|".join(_MONTHS_TA) + "|jan|feb|mar|apr|jun|jul|aug|sept?|oct|nov|dec"
    m = re.search(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s*(?:of )?({names})(?:,? *(20\d\d))?|({names})\s*(\d{{1,2}})(?:st|nd|rd|th)?\b(?:,? *(20\d\d))?", text, re.I)
    if not m:
        return None
    day, name, year = (m[1], m[2], m[3]) if m[1] else (m[5], m[4], m[6])
    name = name.lower()
    month = _MONTHS_TA.index(name) + 1 if name in _MONTHS_TA else next(i for i, x in enumerate(_MONTHS, 1) if x.startswith(name[:3]))
    try:
        d = date(int(year) if year else today.year, month, int(day))
    except ValueError:
        return None
    if not year and d < today - timedelta(days=120):
        d = d.replace(year=today.year + 1)
    return d
