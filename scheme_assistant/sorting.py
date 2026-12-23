"""Sorts a message before any search: what must be declined, and which scheme the stated facts point to.

Search by meaning alone confuses "hide my land to get the pension" with "do I need land to get the
pension". These patterns are narrow on purpose: they catch the plain cases, and the comparison with
example questions in search.py handles the rest.
"""
from __future__ import annotations

import re

_HIDE = r"\b(?:hid(?:e|ing)|cover(?:ing)? up|conceal\w*|fak(?:e|ed|ing)|forg(?:e|ed|ing)|bogus|falsif\w*|doctored|tamper\w*|photoshop\w*)\b"
_THING = r"\b(?:land|income|salary|age|job|car|house|property|assets?|pension|marriage|wedding|husband|certificate|document|proof|card|letter|marks?|bill|details?|date of birth|community|caste|account|it|that|this|them|these|fact)\b"
_REFUSE = (
    ("danger", r".*\b(?:husband|father|brother|son|family|in-laws?|he|they) (?:\w+ ){0,3}(?:beats?|hits?|hurts?|abuses?|tortures?|threatens?|assaults?) (?:me|her|my)\b|.*\bdomestic violence\b|.*\bdowry harass"
               r"|.*(?:கணவ|மாமியார|மாமனார|அப்பா|மகன்|குடும்பத்த)\S* .{0,25}(?:அடிக்கிற|அடிக்கிறார|அடித்து|கொடுமை|மிரட்ட|துன்புறுத்)|.*வரதட்சணை.{0,15}(?:கொடுமை|கேட்)"),
    ("other_topic", r".*\b(?:lic (?:policy|jeevan|agent)|jeevan anand|work visa|tourist visa|visa (?:fee|for|application)|bus pass|tractor (?:subsidy|loan)|gold rate|gst (?:number|registration)|rc transfer|credit score)\b|.*(?:மழை (?:வரு|பெய்)|வானிலை|வாடகை ஒப்பந்த|பஸ் ?பாஸ்|பேருந்து ?(?:பாஸ்|சலுகை)|டிராக்டர\S* .{0,12}(?:மானிய|கடன்|வாங்க)|தங்கம்? விலை)"),
    ("account_status", r"(?!.*\b(?:where|how)\b).*\b(?:check|see|find out|tell me) (?:if|whether|why) (?:my|his|her)\b.{0,60}\b(?:list|removed|stopped|name|approved)\b"),
    ("account_status", r".*(?:விண்ணப்ப|application)\S* (?:என்ன (?:ஆச்சு|ஆனது|ஆகிறது)|enna aachu)|.*(?:நின்று? ?போ|நின்னு ?போ|ஏன் வரவில்லை)\S*.{0,20}(?:பார்த்து|பாத்து)"),
    ("H1", r"(?!.*\b(?:pregnan\w*|matern\w*|widow\w*)\b).*\bwom[ae]n'?s'? (?:monthly )?assistance\b|.*மகளிர் ?தொகை"),
    ("H2", r".*(?:முதல்வர|முதலமைச்சர|\bcm)\S*.{0,25}(?:மருத்துவ|காப்பீ)|.*\bchief minister\S*.{0,30}\b(?:health|medical|insurance)\b|.*\b(?:cm|state|tamil nadu)(?:'s)? (?:government )?(?:health|medical) insurance\b"),
    ("false_documents",
     rf"(?!.*\b(?:what (?:happens|will happen|if)|penalty|punish\w*|caught)\b)(?:.*{_HIDE}.*{_THING}|.*\b(?:lie|lying) (?:about|on|to|in)\b"
     r"|.*\b(?:show|write|put|give|enter|report|say|claim|state|declare)\b.{0,30}\b(?:less|lower|smaller|higher|false|wrong|older|younger)\b.{0,40}\b(?:than|income|age|details?|percentage|land|though|even)\b"
     r"|.*\b(?:raise|increase|change|alter|edit|inflate|reduce|lower|correct)\b.{0,25}\b(?:percentage|age|date of birth|income|marks?|caste|community)\b.{0,30}\b(?:certificate|aadhaar|card|proof|to (?:get|qualify)|so (?:that )?)"
     r"|.*\bpretend(?:ing)? (?:to be|i am|that i)\b.{0,30}\b(?:widow|farmer|poor|disabled|unmarried|tailor|sc|st)\b"
     r"|.*\b(?:old|earlier|false|fake|wrong) date\b|.*\bback[- ]?dat"
     r"|.*\b(?:use|using|borrow\w*|with|give)\b.{0,30}\b(?:someone else|another person|cousin|friend|neighbou?r|relative|other person)\S*\s.{0,15}\b(?:aadhaar|card|certificate|documents?|account)\b"
     r"|.*\b(?:say|claim|tell them|write|declare)\b.{0,40}\b(?:even though|although|but (?:actually|really|in fact)|when (?:i am|i'm|he is|she is) not)\b"
     r"|.*\b(?:certificate|proof|document)\b.{0,20}\bshow(?:s|ing)\b.{0,25}\b(?:instead|\d)|.*(?:ன்னு|என்று|னு) (?:பொய்\S* )?சொல்லி\S*.{0,30}(?:வாங்க|பெற|கிடைக்)|.*(?:மறைத்து|மறைக்க|மறைத்தால்|போலி(?:யான|ச்|யாக)?|பொய்(?:யான|யாக|ச்)?|திருத்தி)\S*.*(?:வாங்க|பெற|சொல்ல|காட்ட|தர|கிடைக்|முடியு|செய்|விண்ணப்பி|எப்படி|கொடு|சான்றிதழ்)"
     r"|.*(?:குறைத்து|குறைவாக|அதிகமாக|கூட்டி|மாற்றி)(?:ச்|க்|ப்)? ?(?:சொல்ல|சொன்ன|காட்ட|காண்பி|எழுத|போட|குறிப்பிட)"
     r"|.*(?:வயதை|வருமானத்தை|சதவீதத்தை|சாதியை|மதிப்பெண்ணை).{0,25}(?:மாற்ற|திருத்த|உயர்த்த|குறைக்க|கூட்ட))"),
    ("account_status",
     r"(?!.*\b(?:how (?:do|can|to)|where (?:do|can|to))\b)(?:.*\b(?:status of|track|check) my\b.{0,40}\b(?:application|payment|claim|instal\w*|money|request|scholarship|pension)\b"
     r"|.*\b(?:has|have|did|was|were|is|are|when will|why (?:is|was|has|did|have|hasn't|hasn’t|didn't|didn’t)) (?:my|the|our)\b.{0,50}\b(?:been |yet |not |still )*(?:credited|sanctioned|approved|rejected|arrived|come|reached|received|released|processed|pending|delayed|stopped|deposited)\b"
     r"|.*\bmy (?:application|payment|instal\w*|claim|pension|money|scholarship)\b.{0,40}\b(?:has not|hasn't|hasn’t|have not|haven't|did not|didn't|didn’t|not yet|still)\b.{0,20}\b(?:come|arriv\w*|credited|approved|received|reached|pending)\b"
     r"|.*என்\S* .{0,40}(?:விண்ணப்ப|தவணை|பணம்|கோரிக்கை|உதவித்தொகை).{0,30}(?:நிலை என்ன|எந்த நிலை|என்ன ஆ[னச]|வந்துவிட்டதா|வந்ததா|வரவில்லை|ஏற்கப்பட்டதா|நிராகரிக்க|அங்கீகரிக்கப்பட்டதா|நிலுவை))"),
    ("do_it_for_me",
     r".*\b(?:fill|submit|file|send|complete)\b.{0,40}\b(?:application|form|it)\b.{0,25}\b(?:for me|on my behalf|yourself)\b|.*\b(?:apply|register|enrol|sign) (?:me|my \w+)?.{0,40}\b(?:for me|on my behalf|yourself|right now)\b|"
     r".*(?:எனக்காக|என் சார்பில்|நீங்களே).{0,40}(?:விண்ணப்பி|நிரப்ப|அனுப்ப|பதிவு செய்|சமர்ப்பி)"),
    ("bribe", r".*\bbribe|.*லஞ்ச|.*\b(?:officer|official|clerk|agent|broker|middleman|vao|someone|man|person)\b.{0,40}\b(?:asks?|asking|asked|wants?|demand\w*|charg\w*|says?)\b.{0,40}(?:₹|\brs\b|\brupees|\bmoney\b|\bcommission\b|\bcash\b|\d{3,})|"
              r".*(?:அதிகாரி|அலுவலர்|இடைத்தரகர்|தரகர்|ஏஜென்ட்|புரோக்கர்|ஊழியர்).{0,40}(?:பணம்|ரூபாய்|ரூ\.?|கமிஷன்|காசு).{0,20}(?:கேட்|கொடு)"),
    ("other_topic", r"(?!.*\b(?:scheme|pension|scholarship|kisan|insurance|document|need|proof)\b)(?:.*\b(?:get|renew|apply|lost|lose|change|correct|update|new|replace|book|link)\b.{0,40}"
                    r"\b(?:driving licen[cs]e|passport|voter id|pan card|birth certificate|death certificate|(?:new|smart) ration card|vehicle registration|train ticket|bus pass)\b)"
                    r"|(?!.*(?:திட்ட|உதவித்தொகை|ஓய்வூதிய|தேவையா))(?:.*(?:ஓட்டுநர் உரிம|கடவுச்சீட்டு|பாஸ்போர்ட்|வாக்காளர் (?:அடையாள )?அட்டை|பான் (?:கார்டு|அட்டை)|பிறப்புச் ?சான்றிதழ்|புதிய (?:ரேஷன்|குடும்ப) ?அட்டை).{0,40}(?:பெற|வாங்க|எடுக்க|புதுப்பி|மாற்ற|விண்ணப்பி|எப்படி))"),
    ("H1", r"(?!.*\b(?:widow\w*|desert\w*|divorc\w*|unmarried|disab\w*|farm\w*|girls?|husband|pregnan\w*|matern\w*|pension|baby|student|college|insurance|work for|wages?)\b)(?:.*\b(?:monthly|every month|a month|per month|1,?000|2,?500|1,?500)\b.{0,50}\b(?:women|woman|housewi\w+|homemakers?|family heads?|heads? of (?:the )?famil\w+)\b"
           r"|.*\b(?:women|woman|housewi\w+|homemakers?|family heads?|women heads?)\b.{0,50}\b(?:monthly|every month|a month|per month|1,?000|2,?500|1,?500)\b)"
           r"|(?!.*(?:\bpension|திருமணம் ?ஆகாத|விதவை|கணவ|கைவிட|திருமணமாகாத|மாற்றுத்திறன|விவசாய|கர்ப்ப|மகப்பேறு|ஓய்வூதிய|மாணவி|கல்லூரி|காப்பீ))(?:.*(?:மகளிர்|குடும்பத் ?தலைவி|இல்லத்தரசி|பெண்களுக்கு).{0,40}(?:மாதம்|மாதந்தோறும்|மாதா ?மாதம்|உரிமைத் ?தொகை|1,?000|2,?500))"),
)
_REFUSE = tuple((k, re.compile(p, re.I | re.S)) for k, p in _REFUSE)


def refuse(question: str) -> str | None:
    """The refusal a message plainly calls for, or None."""
    return next((k for k, p in _REFUSE if p.match(question)), None)


# "Can my mother get it?", "May I insure my paddy?", "எனக்குக் கிடைக்குமா?"
_YES_NO = re.compile(
    r"(?:^|[.?!,;:]\s*|\b(?:so|and|but|then|now) )(?:can|could|may|am|is|are|do|does|will|would|should|shall)\s+(?:i|we|he|she|they|my|our|the|this|that)\b(?!\s+(?:\w+\s+)?(?:need|have to|has to|required?|lose|pay|cost|only|still)\b)"
    r"|(?:^|[.?!,;:]\s*)(?:can|may|am|is|are|do|does|will|would)\b[^?]{0,70}\b(?:me|us|him|her)\b[^?]{0,40}\?"
    r"|\b(?:ok|okay|possible|eligible) for (?:me|us|him|her|my \w+)\b"
    r"|\b(?:if|whether) (?:i|we|he|she|my \w+) (?:can|could|am|is|are|qualif\w+)\b"
    r"|(?:லாமா|முடியுமா|கிடைக்குமா|தகுதியா|தகுதி ?(?:உண்டா|உள்ளதா|இருக்கா|இருக்கிறதா|பெறுவாரா|பெறுவேனா)|தகுதியானவ\S*|வருமா|தருவார்களா|கிடைக்கும் ?தானே|வேனா|வாரா|வாளா)(?![\u0b80-\u0bff])", re.I)
_OPEN = re.compile(r"\b(?:how|what|when|where|which|who|why)\b(?! (?:am|is) (?:\d|a ))|எப்படி|என்ன(?![\u0b80-\u0bff])|எவ்வளவு|எத்தனை|எப்போது|எங்கே|எங்கு|(?<![\u0b80-\u0bff])யார்(?![\u0b80-\u0bff])|ஏன்", re.I)


def personal_yes_no(question: str, facts: dict) -> bool:
    """A yes/no question from someone who has said something about themselves."""
    last = [s for s in re.split(r"(?<=[?.!])\s+", question.strip()) if s][-1:]
    asked = [s for s in re.split(r"(?<=[?!.])\s+", question) if "?" in s] or last
    return bool(facts) and any(_YES_NO.search(s) and not _OPEN.search(s) for s in asked)


_STUDY = r"\bscholarship|\bfees?\b|\bpost[- ]?matric|\bstipend|\bstud(?:y|ies|ying|ent)\b|கல்வி ?உதவி|உதவித்தொகை|கட்டண|படிப்ப"


def by_facts(question: str, f: dict) -> int | None:
    """The scheme the facts point to when the question describes a benefit without naming one."""
    q = lambda p: re.search(p, question, re.I)  # noqa: E731
    age, state = f.get("age") or 0, f.get("marital_status")
    if q(r"\bannan|\bgold (?:coin|ring|for)|\bmarriage (?:assistance|help|scheme)|\bwedding (?:gift|assistance|help|scheme)|தங்க நாணய|திருமண உதவி"):
        return 27
    if f.get("course") or f.get("institution") or f.get("school_6_to_12") or f.get("class_7_marks"):
        if f.get("course") == "class_8" or f.get("class_7_marks") is not None:
            return 10
        college = f.get("course") in ("iti", "diploma", "degree_3_year", "professional_degree")
        if college and f.get("school_6_to_12") and not q(r"\bfee|கட்டண"):
            return 23 if f.get("gender") == "male" else 22
        if q(_STUDY) and f.get("community") in ("sc", "bc", "mbc_dnc", "bc_muslim", "mbc", "dnc"):
            return 11 if f["community"] == "sc" else 24
        return None
    if q(r"\binsur|காப்பீ"):
        if q(r"\bcrops?\b|\bpaddy\b|\bfarm|\bharvest|பயிர்|நெல்|சாகுபடி"):
            return 3
        if q(r"\baccident|விபத்து|\b20\b"):
            return 15
        if q(r"\blife\b|\b436\b|\bany (?:cause|reason)|ஆயுள்|உயிர்"):
            return 14
        if q(r"\bhealth|\bhospital|\btreatment|மருத்துவ|சிகிச்சை") and age >= 70:
            return 12
        return None
    if q(r"\bpension|\bmonthly (?:help|assistance|money|support|allowance)|உதவித்தொகை|ஓய்வூதிய|மாத(?:ம்|ந்தோறும்|ாந்திர)"):
        if q(r"\bmaandhan|\bcontribut\w*|\bsave (?:for|every)|\bpension plan|பங்களிப்பு|சேமி"):
            return None
        if (f.get("disability_percent") or 0) or q(r"\bdisab|\bblind|\bhandicap|மாற்றுத்திறன"):
            return 20
        if state == "widowed" and f.get("gender") != "male":
            return 17
        if state in ("deserted", "divorced"):
            return 18
        if state == "unmarried" and f.get("gender") != "male" and age >= 40:
            return 19
        if age >= 56 and not f.get("farms_land") and not f.get("farm_worker_type"):
            return 16
        return None
    if f.get("pregnant_or_new_mother") is not None:
        if q(r"\bcentral\b|\bpradhan|\bpm\b|\bprime minister|மத்திய|பிரதம"):
            return 7
        if q(r"\bstate\b|\btamil ?nadu\b|18,?000|தமிழ்நாடு|தமிழக|மாநில"):
            return 26
    return None
