"""Reads what a phone or browser heard. Speech arrives without punctuation, and the person may not be able to
tap the tick boxes, so a few spoken words have to do the same job.
"""
from __future__ import annotations

import re

T = "\u0b80-\u0bff"
_DONT_KNOW = re.compile(r"\b(?:don'?t|do not) know\b|\bnot sure\b|\bno idea\b|தெரியாது|தெரியல|தெரியவில்லை", re.I)
_RESULTS = re.compile(r"^\W*(?:please )?(?:show|see|tell|give)(?: me)?(?: the| my)? results?(?: now)?\W*$|^\W*results?\W*$|^\W*(?:இப்போதே |இப்ப )?முடிவ\S*(?: (?:காட்ட|காமி|சொல்)\S*)?\W*$", re.I)
_GO = re.compile(rf"^\W*(?:yes|yeah|ok|okay|continue|next|go on|done|that'?s (?:it|all))\W*$|^\W*(?:ஆம்|ஆமா|ஆமாம்|ஆமாங்க|சரி|தொடர்க|தொடரு\S*|அடுத்து|அடுத்தது|ஓகே|அவ்வளவுதான்)\W*$", re.I)
_NONE = re.compile(r"^\W*(?:no|nope|none|nothing|none of (?:these|them|the above)|nobody|no one)\W*$|^\W*(?:(?:இவை|இதில்|இதுல) )?(?:எதுவும் |எதுவுமே |ஒண்ணும் )?(?:இல்லை|இல்ல|இல்லைங்க|இல்லீங்க|கிடையாது)\W*$", re.I)

# The tick boxes of the first question, in the words people say.
_SITUATIONS = {
    "farm": r"\bfarm(?:er|ers|ing)?\b|\bagricultur\w*|\bcultivat\w*|விவசாய|வெவசாய|உழவ",
    "study": r"\bstudent\b|\bstud(?:y|ies|ying)\b|\bcollege\b|\bscholarship\b|மாணவ|மாணவி|படிக்கிற|படிக்கிறே|படிக்கிறா|கல்லூரி|காலேஜ்",
    "mother": r"\bpregnan\w*|\bnew mother\b|\bnew ?born\b|\bmaternity\b|கர்ப்ப|கர்ப்பிணி|மாசமா|மாதமாக இரு|புதிய தாய்|பிரசவ",
    "girl": r"\bparent of a\b.*\bgirl\b|\b(?:young|small|little|baby) (?:girl|daughter)\b|\bgirl child\b|பெண் குழந்தை|பொம்பள பிள்ளை|சின்ன பொண்ணு",
    "support": r"\bwidow\w*|\bsingle\b|\bseparated\b|\bdivorc\w*|\bdeserted\b|\bdisab\w*|\bhandicap\w*|விதவை|கணவர் இறந்|தனித்து|கைவிட|மாற்றுத்திறன|ஊனமுற்ற",
    "elder": r"\bold age\b|\belder\w*|\bsenior citizen\b|\b(?:above|over) (?:60|sixty)\b|\b(?:60|sixty) (?:or|and) (?:above|over)\b|முதியோர்|வயதானவ|வயசான|60 வய\S* ?(?:மேல்|மேலே)|60-?க்கு மேல்|அறுபது வய\S* ?(?:மேல்|மேலே)",
    "work": r"\bcraft\w*|\bartisan\b|\bdaily wage\w*|\bcoolie\b|\bown (?:work|business)\b|\bself[- ]employ\w*|\btailor\b|\bcarpenter\b|கைவினை|கூலி|சுயதொழில்|சொந்தத்? ?தொழில்|தையல்|தச்ச",
    "home": r"\bgas\b|\bcylinder\b|கேஸ்|சிலிண்டர்|எரிவாயு",
    "insurance": r"\binsurance\b|காப்பீ|இன்சூரன்ஸ்",
    "wedding": r"\bwedding\b|\bmarriage\b|\bgetting married\b|(?:பெண்ணுக்கு|மகளுக்கு|பொண்ணுக்கு|தங்கைக்கு|தங்கச்சிக்கு|அக்காவுக்கு)\S* (?:திருமணம்|கல்யாணம்)|^\W*(?:திருமணம்|கல்யாணம்)\W*$",
}
_SITUATIONS = {k: re.compile(p, re.I) for k, p in _SITUATIONS.items()}
_NOT = re.compile(rf"\b(?:not|no|never|isn't|don't)\b|(?<![{T}])(?:இல்லை|இல்ல|கிடையாது)(?![{T}])", re.I)

# Questions with no question word at the start: "will the money come", "பணம் வருமா", "அட்டை இருக்கா".
_QUESTION = re.compile(
    r"\b(?:will|can|could|should|must|do|does|did|is|are|was) (?:i|we|he|she|they|it|there|the|my|our)\b|\b(?:how|when|where|which|who|why)\b|"
    rf"எத்தனை|என்னென்ன|எப்ப(?:டி|ோது|ோ)?(?![{T}])|எங்க(?:ே|ு)?(?![{T}])|எவ்வளவு|எவ்ளோ|(?<![{T}])(?:யார்|யாரு|ஏன்|எந்த)|"
    rf"(?:முடியு|வரு|வேணு|வேண்டு|கிடைக்கு|லா|ஆகு|தரு|இருக்கு|போது)மா(?![{T}])|(?:இருக்கா|உண்டா|உள்ளதா|தேவையா|தானா|கூடாதா)(?![{T}])", re.I)


def sounds_like_question(text: str) -> bool:
    return bool(_QUESTION.search(text))


def with_question_mark(text: str) -> str:
    """The rest of the app expects "?" at the end of a question; a microphone never writes one."""
    return text if "?" in text or _DONT_KNOW.search(text) else text.rstrip(" .") + "?"


def wants_results(text: str) -> bool:
    return bool(_RESULTS.match(text))


def goes_on(text: str) -> bool:
    return bool(_GO.match(text))


def says_none(text: str) -> bool:
    return bool(_NONE.match(text))


def doesnt_know(text: str) -> bool:
    return bool(_DONT_KNOW.search(text)) and len(text.split()) < 6


def situations(text: str) -> list[str]:
    """The tick boxes named in a short reply. Longer ones, and any with a "not" in them, are read as a sentence."""
    return [] if len(text.split()) > 6 or _NOT.search(text) else [k for k, p in _SITUATIONS.items() if p.search(text)]
