"""The conversation behind the chat page.

It is an MCP client: search, details, eligibility and the next question all come from the four tools
in server.py. No language model takes part. Fixed patterns read the message, and every sentence
shown is either written here or quoted from a saved document, so nothing can be made up.

The server keeps nothing. The page sends the whole state with each message and gets it back.
"""
from __future__ import annotations

import re
import unicodedata
from collections.abc import Awaitable, Callable
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from . import voice
from . import wording as w
from .facts import T, UNKNOWN, read_answer, read_facts
from .profile import Profile, question as profile_question
from .search import ANY_NAME
from .sorting import by_facts, personal_yes_no, refuse
from .spoken import in_english_letters, written
from .text import tokens

Call = Callable[[str, dict], Awaitable[dict]]
Lang = Literal["en", "ta"]


class State(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lang: Lang = "en"
    profile: Profile = Profile()
    skipped: list[str] = Field(default=[], max_length=80)
    focus: list[int] = Field(default=[], max_length=40)  # the schemes being checked
    asking: str | None = Field(default=None, max_length=40)
    asked_again: str | None = Field(default=None, max_length=40)


class Turn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    state: State = State()
    action: Literal["message", "answer", "family", "situations", "check", "about", "results", "continue"]
    text: str = Field(default="", max_length=500)
    value: bool | int | float | str | None = None
    choices: list[str] = Field(default=[], max_length=12)
    scheme_id: int | None = Field(default=None, ge=1, le=99)
    spoken: bool = False  # the message came from the microphone


TEXT = {
    "hello": ("Tell me a little about yourself, or ask about a scheme. You can also start by choosing what fits you.",
              "உங்களைப் பற்றிச் சொல்லுங்கள், அல்லது ஒரு திட்டத்தைப் பற்றிக் கேளுங்கள். உங்களுக்குப் பொருந்துவதைத் தேர்ந்தெடுத்தும் தொடங்கலாம்."),
    "situations": ("Which of these fits you, or the person who needs help? Choose all that apply.",
                   "உங்களுக்கு, அல்லது உதவி தேவைப்படுபவருக்கு, எவை பொருந்தும்? பொருந்துவதை எல்லாம் தேர்ந்தெடுங்கள்."),
    "say_situation": ("Please say what fits you. For example: farmer, student, widow, or above 60.",
                      "உங்களுக்குப் பொருந்துவதைச் சொல்லுங்கள். உதாரணமாக: விவசாயி, மாணவர், விதவை, 60 வயதுக்கு மேல்."),
    "not_understood": ("I didn't understand that. Please choose an answer, or type it in a few words.",
                       "அது எனக்குப் புரியவில்லை. ஒரு பதிலைத் தேர்ந்தெடுங்கள், அல்லது சில சொற்களில் எழுதுங்கள்."),
    "checking": ("Checking {name}.", "{name}: தகுதியைப் பார்க்கிறேன்."),
    "no_documents": ("I don't know. The official documents I have don't say which papers {name} needs. Ask when you apply.",
                     "எனக்குத் தெரியாது. {name} பெற எந்த ஆவணங்கள் வேண்டும் என்று என்னிடம் உள்ள அதிகாரப்பூர்வ ஆவணங்களில் இல்லை. விண்ணப்பிக்கும்போது கேளுங்கள்."),
    "no_apply": ("I don't know. The official documents I have don't say how to apply for {name}.",
                 "எனக்குத் தெரியாது. {name} பெற எப்படி விண்ணப்பிப்பது என்று என்னிடம் உள்ள அதிகாரப்பூர்வ ஆவணங்களில் இல்லை."),
    "closest": ("I can't give an exact answer to that. These are the closest parts of the official documents on {name}. They may not have your answer.",
                "இதற்குச் சரியான பதிலை என்னால் தர முடியவில்லை. {name} பற்றிய அதிகாரப்பூர்வ ஆவணங்களில் இதற்கு நெருக்கமான பகுதிகள் இவை. உங்கள் பதில் இவற்றில் இல்லாமலும் இருக்கலாம்."),
    "error": ("Something went wrong. Please try again.", "ஏதோ தவறு நடந்தது. மீண்டும் முயலுங்கள்."),
}

# What the person wants to know about a scheme. The first match wins.
_ASPECTS = (
    ("documents", r"\bdocuments?\b|\bpapers?\b|\bcertificates?\b|\bproofs?\b|ஆவண|சான்றிதழ்|என்ன சான்று"),
    ("other", r"\b(?:premium|interest|deadline|last date|withdraw\w*|cancel\w*|stop|leave|penalty|renew\w*|status|expire\w*|fee|pay|days|how (?:soon|long)|when)\b|"
              r"பிரீமிய|வட்டி|கடைசி (?:தேதி|நாள்)|கட்டணம்|எப்போது|எத்தனை நாள்|எவ்வளவு நாள்|கட்ட வேண்டும்|செலுத்த"),
    ("apply", r"\bapply|\bapplication\b|\bregister|\benrol|\bwhere (?:do|can|should)\b|விண்ணப்பி|பதிவு செய்|எங்கே|எங்கு|எப்படி(?:ப்)? (?:சேர|பெற)"),
    ("who", r"\bwho\b|\beligib|\bqualif|\bage limit\b|\brules?\b|\bconditions?\b|(?<![\u0b80-\u0bff])யார்|(?<!வருவாய் வழி மற்றும் )தகுதி|விதி|வயது வரம்பு|வருமான வரம்பு"),
    ("benefit", r"\bhow much\b|\bbenefits?\b|\bamount\b|\bwhat (?:is|are|does)\b|\bmoney\b|\btell me\b|\babout\b|\bis there\b|\bwhich scheme\b|எவ்வளவு|என்ன கிடைக்கும்|பணம்|தொகை|பற்றி|என்றால் என்ன|உள்ளதா|உண்டா|எந்தத் திட்ட|திட்டம் எது"),
)
_DISCOVER = re.compile(
    r"\b(?:which|what|any|all|other|list|show|find)\b[^.?]{0,30}\b(?:schemes|benefits|programmes|programs)\b|\bwhat (?:help|support|assistance) (?:can|is|do)\b|"
    r"\b(?:which|what) (?:government )?(?:scheme|help)s? can (?:i|we|he|she|my)\b|"
    rf"(?:என்ன|என்னென்ன|எந்த|எந்தெந்த|ஏதாவது|எல்லா|வேறு)(?:ப்|த்|ச்|க்)?\s*(?:அரசு(?:த்)?\s*)?(?:திட்டங்க|உதவிக|சலுகை)|எந்தத்?\s*திட்டம்\s*(?:எனக்கு|கிடைக்கும்|பொருந்தும்)|எனக்கு\S*\s*(?:என்ன|எந்த)\S*\s*(?:அரசு(?:த்)?\s*)?திட்ட", re.I)
_CAN_I = re.compile(
    r"\b(?:can|could|will|would|may|do|does|am|is|are)\s+(?:(?:i|we|he|she|they|it|my|our|a|an|the)\b[\w' -]{0,40}?)?\s*\b(?:get|join|receive|apply|open|take|enrol|qualify|eligible|claim|ask|have|be covered|covered)\b|"
    r"\beligible\b|\bqualify\b|கிடைக்குமா|தகுதியா|தகுதி (?:உண்டா|உள்ளதா|இருக்கிறதா)|தகுதியானவ|பெறலாமா|சேரலாமா|பெற முடியுமா|சேர முடியுமா|தொடங்கலாமா|விண்ணப்பிக்கலாமா|வாங்கலாமா", re.I)
_HOW = re.compile(r"\b(?:how|what)\b|(?:^|[.?!,]\s*)(?:when|where|which|who)\b|எப்படி|என்ன(?![\u0b80-\u0bff])|எவ்வளவு|எப்போது|எங்கே|(?<![\u0b80-\u0bff])யார்", re.I)
_HOW_MUCH = re.compile(r"\bhow much\b|\bamount\b|எவ்வளவு", re.I)
# Words that ask for the amount of a whole scheme. Any other word ("premium", "instalment", "second child") asks about a part of it.
_PLAIN_WORDS = frozenset(tokens(
    "how much is the a an of for in from by to does do can will i we you my me get give given gives receive money cash amount rupees rs per each every month monthly year yearly total "
    "what scheme yojana pension scholarship assistance help benefit under paid pay "
    "எவ்வளவு பணம் தொகை ரூபாய் காசு கிடைக்கும் தருவார்கள் கொடுப்பார்கள் தரும் வரும் தருகிறார்கள் கிடைக்கிறது மாதம் மாதத்துக்கு மாதத்திற்கு மாதா ஆண்டுக்கு வருடத்துக்கு வருடம் ஆண்டு "
    "எனக்கு எங்களுக்கு திட்டம் திட்டத்தில் திட்டத்தின் உதவி உதவித்தொகை ஓய்வூதியம் பென்ஷன் என்ன எத்தனை மொத்தம்"))
_RUPEES = re.compile(r"\bRs ([\d.,]*\d(?: lakh)?)")
_GREETING = re.compile(r"^\s*(?:hi|hello|hey|help|start|vanakkam|வணக்கம்|உதவி|தொடங்கு)[\s!.]*$", re.I)
# These refusals come from likeness alone and mean "off topic". They give way when the message plainly
# asks for a list of schemes or states facts. Every other refusal stands.
_SOFT = {"other_topic", "future", "override"}

_SITUATION_FACTS = {
    "farm": lambda p: p.farms_land or p.owns_farmland or p.farm_worker_type not in (None, "none"),
    "study": lambda p: p.course or p.institution,
    "mother": lambda p: p.pregnant_or_new_mother,
    "girl": lambda p: p.daughters or p.youngest_daughter_age is not None,
    "support": lambda p: p.marital_status in ("widowed", "deserted", "divorced") or (p.disability_percent or 0) >= 40
    or (p.marital_status == "unmarried" and (p.age or 0) >= 50),
    "elder": lambda p: (p.age or 0) >= 60,
    "work": lambda p: p.traditional_trade or p.will_do_manual_work or p.self_employed or p.farm_worker_type == "agricultural_labourer",
    "home": lambda p: p.household_has_lpg is False,
    "insurance": lambda p: p.has_bank_account,
    "wedding": lambda p: p.getting_married,
}


# Asked first when they would settle as many schemes as another question: one answer often ends the matter.
_DECISIVE = ("age", "gender", "marital_status", "disability_percent", "pregnant_or_new_mother", "community", "course", "owns_farmland", "getting_married")


def language(text: str, current: Lang) -> Lang:
    if re.search(rf"[{T}]", text) or in_english_letters(text):
        return "ta"
    # A bare number, or "SC", does not switch a Tamil conversation to English.
    return "en" if len(re.findall(r"[A-Za-z]{2,}", text)) >= 3 else current


_WILL_THEY = re.compile(r"\b(?:will|would|can|could|does) (?:the )?(?:govt|government|they|state)\b", re.I)


def is_question(text: str) -> bool:
    return bool("?" in text or _WILL_THEY.search(text) or _CAN_I.search(text) or _HOW.search(text) or _DISCOVER.search(text))


def aspect(text: str) -> str:
    return next((name for name, p in _ASPECTS if re.search(p, text, re.I)), "other")


def options(field: str) -> dict[str, tuple[str, str]] | None:
    if field in w.OPTIONS:
        return w.OPTIONS[field]
    return w.YES_NO if "bool" in str(Profile.model_fields[field].annotation) else None


class Conversation:
    def __init__(self, call: Call, state: State):
        self.call, self.s = call, state
        self.blocks: list[dict] = []
        self.heard: list[str] = []

    # Wording
    @property
    def i(self) -> int:
        return 1 if self.s.lang == "ta" else 0

    def say(self, key: str, **kw) -> None:
        self.blocks.append({"type": "text", "key": key, "text": TEXT[key][self.i].format(**kw)})

    def name(self, s: dict) -> str:
        return s["name_ta" if self.i else "name_en"]

    def rule(self, text: str) -> str:
        return w.RULES_TA[text] if self.i else text

    def fact_text(self, field: str, value: Any) -> str:
        opts = options(field)
        if opts:
            key = {True: "yes", False: "no"}.get(value, value) if isinstance(value, bool) else value
            return opts[key][self.i]
        if field in ("annual_family_income", "own_annual_income", "fixed_assets", "family_monthly_pension"):
            return "₹" + _indian(int(value))
        return f"{value:g}" if isinstance(value, float) else str(value)

    # Facts
    def learn(self, facts: dict) -> None:
        if not facts:
            return
        if facts.get("marital_status") in ("widowed", "unmarried") and self.s.profile.legal_separation is None:
            facts = {"legal_separation": False, **facts}  # no marriage to be separated from
        self.s.profile = self.s.profile.model_copy(update=facts)
        self.s.skipped = [f for f in self.s.skipped if f not in facts]
        self.heard += [f for f in facts if f not in self.heard]

    def known(self) -> dict:
        return self.s.profile.model_dump(exclude_none=True)

    # One turn
    async def run(self, t: Turn) -> dict:
        if t.action == "message" and t.spoken:
            await self.spoken(unicodedata.normalize("NFC", t.text.strip()))
        elif t.action == "message":
            await self.message(t.text.strip())
        elif t.action == "answer":
            field = self.s.asking
            if field not in Profile.model_fields:
                await self.go_on()
            elif t.value is None:
                self.s.skipped.append(field)
                await self.go_on()
            else:
                value = {"yes": True, "no": False}.get(t.value, t.value) if options(field) is w.YES_NO else t.value
                self.learn({field: getattr(Profile(**{field: value}), field)})
                await self.go_on()
        elif t.action == "family":
            fields = w.GROUPS[self.s.asking][1] if self.s.asking in w.GROUPS else ()
            if "unknown" in t.choices:
                self.s.skipped += [f for f in fields if getattr(self.s.profile, f) is None]
            else:
                self.learn({f: f in t.choices for f in fields})
            await self.go_on()
        elif t.action == "situations":
            self.s.focus = sorted({i for c in t.choices if c in w.SITUATIONS for i in w.SITUATIONS[c]["schemes"]})
            await (self.go_on() if self.s.focus else self.situations())
        elif t.action == "check" and t.scheme_id:
            await self.check_one(t.scheme_id)
        elif t.action == "about" and t.scheme_id:
            await self.about(t.scheme_id, "benefit", [])
        elif t.action == "results":
            await self.results()
        else:
            await self.go_on()
        return self.reply()

    def reply(self) -> dict:
        facts = [{"field": f, "label": w.FIELDS[f][1 + self.i], "value": self.fact_text(f, v), "new": f in self.heard} for f, v in self.known().items()]
        return {"state": self.s.model_dump(exclude_none=True), "facts": facts, "blocks": self.blocks}

    async def spoken(self, text: str) -> None:
        """A message from the microphone. Someone who can't see or tap the tick boxes can say them instead."""
        ask, on_tick_boxes = self.s.asking, not self.s.asking and not self.s.focus
        if self.s.focus and voice.wants_results(text):
            return await self.results()
        if ask in w.GROUPS:
            if voice.says_none(text):
                self.learn({f: False for f in w.GROUPS[ask][1]})
                return await self.go_on()
            if voice.doesnt_know(text):
                self.s.skipped += [f for f in w.GROUPS[ask][1] if getattr(self.s.profile, f) is None]
                return await self.go_on()
        if is_question(text) or voice.sounds_like_question(text):
            return await self.message(voice.with_question_mark(text))
        if on_tick_boxes and not refuse(written(text)):
            named = voice.situations(text)
            if named or voice.goes_on(text):
                self.s.lang = language(text, self.s.lang)
                # "Gas connection" names the box "need a gas connection", and "above 60" is not an age of 60.
                self.learn({k: v for k, v in read_facts(written(text)).items() if k != "household_has_lpg" and not (k == "age" and "elder" in named)})
                if await self.tick(named):
                    return
            # A short statement of fact needs no search, which can mistake it for something to refuse.
            if not re.search(r"\d{5,}", text) and len(text.split()) <= 6 and (facts := read_facts(written(text))):
                self.s.lang = language(text, self.s.lang)
                self.learn(facts)
                return None if await self.tick([]) else self.situations()
            if voice.goes_on(text) or voice.says_none(text) or voice.doesnt_know(text):
                self.say("say_situation")
                return self.situations()
        await self.message(text)
        if on_tick_boxes and self.heard and self.blocks[-1]["type"] == "situations":
            shown = self.blocks.pop()
            if not await self.tick([]):
                self.blocks.append(shown)

    async def tick(self, named: list[str]) -> bool:
        """Go on with the situations that were said, or that the known facts show."""
        picked = [k for k, test in _SITUATION_FACTS.items() if k in named or test(self.s.profile)]
        self.s.focus = sorted({i for k in picked for i in w.SITUATIONS[k]["schemes"]})
        if picked:
            await self.go_on()
        return bool(picked)

    async def message(self, text: str) -> None:
        text = unicodedata.normalize("NFC", text)
        self.s.lang = language(text, self.s.lang)
        if not text or _GREETING.match(text):
            self.say("hello")
            return self.situations()

        # An answer to the question just asked
        ask = self.s.asking
        if ask and (not is_question(text) or "?" not in text and re.search(r"\bi (?:don'?t|do not) know\b", text, re.I)) and not re.search(r"(?:\d[ -]?){10,}", text):
            if ask in w.GROUPS and re.search(r"^\s*(?:no|none|nobody|no one)\b|இல்லை|யாரும்", text, re.I) and len(text.split()) < 5:
                self.learn({f: False for f in w.GROUPS[ask][1]})
                return await self.go_on()
            if ask in Profile.model_fields:
                got = read_answer(ask, text, options(ask))
                if got is UNKNOWN:
                    self.s.skipped.append(ask)
                    return await self.go_on()
                if got is not None:
                    # A short reply is about what was asked. It may add facts, but never changes one already told.
                    told = {k: v for k, v in read_facts(text).items() if getattr(self.s.profile, k) is None and k not in ("gender", "institution")} if len(text.split()) > 3 else {}
                    self.learn({**told, ask: got})
                    return await self.go_on()

        plain = written(text)
        facts = read_facts(plain)
        personal = personal_yes_no(plain, facts)
        found = await self.call("search_schemes", {"question": text, "limit": 8, "about_person": personal and (len(facts) > 1 or bool(facts.keys() & {"disability_percent", "marital_status"}))})
        text = plain
        refused = found["status"] != "answer"
        broad = bool(_DISCOVER.search(text))
        if refused and (found["reason"] not in _SOFT or not (broad or (facts and not is_question(text)))):
            if ask and not is_question(text) and found["reason"] != "private_data" and not refuse(text):
                return await self.not_understood(ask)
            self.blocks.append({"type": "refusal", "status": found["status"], "text": found["message_ta" if self.i else "message_en"]})
            return
        self.learn(facts)
        if broad:
            self.s.focus = []
            return self.situations()
        if not is_question(text):
            if facts:
                return await self.go_on() if self.s.focus else self.situations()
            if ask:
                return await self.not_understood(ask)
        ids = [s["id"] for s in found["schemes"]]
        kind = aspect(text)
        short, sure = [self.short(a) for a in found["answers"]], any(a["sure"] for a in found["answers"])
        if personal or (_CAN_I.search(text) and not (_HOW.search(text) and kind != "who") and kind != "documents"):
            scheme = ids[0] if found["named"] else by_facts(text, self.known()) or await self.most_likely(ids)
            self.blocks += short if scheme == ids[0] and sure else []
            await self.check_one(scheme)
            if self.blocks[-1]["type"] == "results":  # the verdict replaces a general yes or no
                self.blocks = [b for b in self.blocks if not (b["type"] == "answer" and re.match(r"(?:Yes|No)\b|ஆம்|இல்லை", b["text"]))]
        else:
            if kind == "benefit" and _HOW_MUCH.search(text):
                short = await self.about_amount(text, ids[0], found["answers"])
            if short and not sure and kind == "other":
                self.say("closest", name=self.name(found["schemes"][0]))
            self.blocks += short
            await self.about(ids[0], "benefit" if short and kind == "other" else kind, found["passages"])
        self.blocks.append({"type": "also", "schemes": [{"id": s["id"], "name": self.name(s)} for s in found["schemes"][1:3]]})

    async def about_amount(self, text: str, scheme_id: int, answers: list[dict]) -> list[dict]:
        """The short answers to "how much?". When it is asked about the scheme as a whole, only those that give
        the scheme's own amount are kept: the closest wording can be a website, an age or an income limit."""
        d = await self.call("get_scheme_details", {"scheme_id": scheme_id})
        plain = _PLAIN_WORDS | set(tokens(f"{d['name_en']} {d['name_ta']}"))
        # A Tamil word with another case ending has the same stem, so the stem decides.
        if any(tokens(word)[-1:] and tokens(word)[-1] not in plain for word in re.sub(rf"(?:{ANY_NAME.pattern})\S*", " ", text, flags=re.I).split()):
            return [self.short(a) for a in answers]
        main = _RUPEES.search(d["benefit_en"])
        return [self.short(a) for a in answers if (main[1] in _RUPEES.findall(a["text_en"]) if main else _RUPEES.search(a["text_en"]))]

    async def not_understood(self, ask: str) -> None:
        """Ask once more; after a second reply that can't be read, move on as if it were unknown."""
        if self.s.asked_again == ask and ask in Profile.model_fields:
            self.s.skipped.append(ask)
        else:
            self.s.asked_again = ask
            self.say("not_understood")
        await self.go_on()

    def short(self, a: dict) -> dict:
        """A one or two sentence answer with the words of the document it rests on."""
        return {"type": "answer", "text": a["text_ta" if self.i else "text_en"],
                "quote": {"text": a["document_says"], "url": a["source_url"], "page": a["source_page"], "checked": a["date_checked"]}}

    # Eligibility
    async def most_likely(self, ids: list[int]) -> int:
        """No scheme was named: take the closest one that the stated facts do not already rule out."""
        checked = (await self.call("check_eligibility", {"profile": self.known(), "scheme_ids": ids}))["results"]
        return next((r["scheme_id"] for r in checked if r["verdict"] != "not eligible"), ids[0])

    def situations(self) -> None:
        self.s.asking = None
        p = self.s.profile
        picked = [k for k, test in _SITUATION_FACTS.items() if test(p)]
        self.blocks.append({"type": "situations", "text": TEXT["situations"][self.i], "picked": picked,
                            "options": [{"key": k, "label": v["ta" if self.i else "en"]} for k, v in w.SITUATIONS.items()]})

    async def check_one(self, scheme_id: int) -> None:
        self.s.focus = [scheme_id]
        details = await self.call("get_scheme_details", {"scheme_id": scheme_id})
        checked = (await self.call("check_eligibility", {"profile": self.known(), "scheme_ids": [scheme_id]}))["results"][0]
        if checked["verdict"] == "needs more info":
            self.say("checking", name=self.name(details))
        await self.go_on()

    async def go_on(self) -> None:
        """Ask the next question, or show the results when nothing is left to ask."""
        if not self.s.focus:
            return self.situations()
        left = await self.call("list_missing_details", {"profile": self.known(), "scheme_ids": self.s.focus, "limit": 10})
        todo = [q for q in left["questions"] if q["field"] not in self.s.skipped]
        if not todo:
            return await self.results()
        field = min(todo, key=lambda q: (-len(q["helps_decide"]), q["field"] not in _DECISIVE))["field"]
        group = next((g for g, (_, opts) in w.GROUPS.items() if field in opts and sum(q["field"] in opts for q in todo) > 1), None)
        progress = {"open": len(left["schemes_still_open"]), "can_finish": len(self.s.focus) > 1}
        if group:
            self.s.asking = group
            self.blocks.append({"type": "family", "text": w.GROUPS[group][0][self.i], **progress,
                                "options": [{"key": f, "label": label[self.i]} for f, label in w.GROUPS[group][1].items()]})
            return
        self.s.asking = field
        opts = options(field)
        self.blocks.append({
            "type": "question", "field": field, "kind": "choice" if opts else "number", **progress,
            "text": profile_question(field)["ask_ta"] if self.i else w.FIELDS[field][0],
            "options": [{"key": k, "label": v[self.i]} for k, v in (opts or {}).items()],
        })

    async def results(self) -> None:
        self.s.asking = None
        focus = self.s.focus
        checked = (await self.call("check_eligibility", {"profile": self.known()}))["results"]
        groups: dict[str, list] = {"eligible": [], "needs more info": [], "not eligible": []}
        for r in checked:
            # Outside what was asked about, mention only schemes that are already a clear yes.
            if r["scheme_id"] in focus or (r["verdict"] == "eligible" and len(focus) != 1):
                groups[r["verdict"]].append(await self.card(r))
        self.blocks.append({"type": "results", "single": len(focus) == 1, "eligible": groups["eligible"],
                            "more": groups["needs more info"], "no": groups["not eligible"]})

    async def card(self, r: dict) -> dict:
        d = await self.call("get_scheme_details", {"scheme_id": r["scheme_id"]})
        link = lambda s: {"url": s["url"], "checked": s["date_checked"], "quote": s["document_says"]}  # noqa: E731
        return {
            **self.scheme(d), "verdict": r["verdict"],
            "met": [{"text": self.rule(m["rule"]), **link(m["source"])} for m in r.get("rules_met", [])],
            "failed": [{"text": self.rule(m["rule_not_met"]), **link(m["sources"][0])} for m in r.get("reasons", [])],
            "unknown": [self.rule(x) for x in r.get("still_unknown", [])],
            "confirm": [self.rule(x) for x in r.get("confirm_before_applying", [])],
        }

    def scheme(self, d: dict) -> dict:
        docs = [x for x in d["documents_needed"] if x != w.NOT_STATED]
        how = None if d["how_to_apply"].startswith(w.NOT_STATED) else w.APPLY_TA[d["id"]] if self.i else d["how_to_apply"]
        return {
            "id": d["id"], "name": self.name(d), "benefit": d["benefit_ta" if self.i else "benefit_en"],
            "documents": [w.DOCUMENTS_TA[x] if self.i else x for x in docs], "how": how, "apply_url": d["apply_url"],
            "note": (w.NOTES_TA[d["id"]] if self.i else d["note"]) if d["note"] else None,
            "documents_url": (d.get("documents_source") or {}).get("url"),
            "documents_note": (w.DOCUMENTS_NOTES_TA[d["id"]] if self.i else d["documents_note"]) if d.get("documents_note") else None,
            "sources": [{"url": s["url"], "checked": s["date_checked"]} for s in d["sources"]],
        }

    # Questions about a scheme
    async def about(self, scheme_id: int, kind: str, passages: list[dict]) -> None:
        d = await self.call("get_scheme_details", {"scheme_id": scheme_id})
        s = self.scheme(d)
        self.s.asking = None
        block = {"type": "about", "aspect": kind, "scheme": s, "passages": [], "rules": []}
        if kind == "documents" and not s["documents"]:
            self.say("no_documents", name=s["name"])
            block["aspect"] = "apply"
        elif kind == "apply" and not s["how"]:
            self.say("no_apply", name=s["name"])
            block["aspect"] = "benefit"
        elif kind == "who":
            r = (await self.call("check_eligibility", {"profile": {}, "scheme_ids": [scheme_id]}))["results"][0]
            block["rules"] = [self.rule(x) for x in [*r.get("still_unknown", []), *r.get("confirm_before_applying", [])]]
        elif kind == "other":
            # Related text is never shown as if it were the answer.
            self.say("closest", name=s["name"])
            own = [p for p in passages if scheme_id in p["scheme_ids"]][:2]
            block["passages"] = [{"text": p["text"], "url": p["source_url"], "page": p["source_page"], "checked": p["date_checked"],
                                  "warning": (w.WARNINGS_TA[p["warning"]] if self.i else p["warning"]) if p.get("warning") else None} for p in own]
        self.blocks.append(block)


def _indian(n: int) -> str:
    """1,50,000 rather than 150,000."""
    s = str(n)
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    return re.sub(r"(?<=\d)(?=(?:\d\d)+$)", ",", head) + "," + tail
