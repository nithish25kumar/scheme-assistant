"""Hybrid search: BM25 keywords plus multilingual embeddings, joined by reciprocal rank.

Before answering, the question is compared with example questions the app must not answer
(other topics, unconfirmed schemes, payment status and so on). If the nearest example is one
of those, or nothing is close enough, search returns a refusal instead of passages.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np

from .embed import embed
from .sorting import refuse
from .spoken import written
from .text import tokens

DATA = Path(__file__).parent / "data"
RRF_K = 20
STRONG_MATCH = 10.0  # BM25 score of a clear keyword match
# Passage order: tuned on eval/dev_questions.json, never on the 100 test questions.
KEYWORD_WEIGHT, SCHEME_WEIGHT = 0.3, 2.0
# A short answer is shown only when the question is close enough to one the answer was written for,
# and below SURE it is shown as the closest thing found, not as the answer.
WORD_WEIGHT, ANSWER_FLOOR, SURE, NEAR_TIE = 0.35, 0.42, 0.53, 0.08
# A refusal decided by likeness alone gives way when it was close and a short answer fits well.
CLOSE_CALL, GOOD_ANSWER, SURE_ANSWER = 0.06, 0.58, 0.9

NOT_COVERED = {
    "message_en": "I don't know. The official documents I have don't cover this.",
    "message_ta": "எனக்குத் தெரியாது. என்னிடம் உள்ள அதிகாரப்பூர்வ ஆவணங்களில் இது இல்லை.",
}
OTHER_STATE = {
    "message_en": "I don't know. I only cover central schemes and Tamil Nadu schemes, not other states' own schemes.",
    "message_ta": "எனக்குத் தெரியாது. மத்திய அரசு மற்றும் தமிழ்நாடு அரசுத் திட்டங்கள் மட்டுமே என்னிடம் உள்ளன; பிற மாநிலத் திட்டங்கள் இல்லை.",
}
_STATES = re.compile(
    r"\b(kerala|karnataka|andhra|telangana|puducherry|pondicherry|maharashtra|gujarat|goa|odisha|orissa|bihar|jharkhand|"
    r"chhattisgarh|madhya pradesh|uttar pradesh|uttarakhand|rajasthan|punjab|haryana|delhi|himachal|kashmir|west bengal|"
    r"assam|tripura|manipur|meghalaya|mizoram|nagaland|arunachal|sikkim)\b"
    r"|கேரள|கர்நாடக|ஆந்திர|தெலங்கான|தெலுங்கான|புதுச்சேரி|மகாராஷ்டிர|குஜராத்|கோவா|ஒடிசா|பீகார்|ராஜஸ்தான்|பஞ்சாப்|டெல்லி|மேற்கு வங்க", re.I)
# Proper names only. A question that names a scheme is about that scheme, whatever else it mentions.
_NAMES = {
    1: r"pm[- ]?kisan(?![- ]?ma)|kisan samman|பிஎம் ?கிசான்(?! மா)|(?<!மான்தன் )கிசான் (?:பணம்|காசு|தவணை|திட்ட)|கிசான் சம்மான்", 2: r"pm-?kmy|kisan ma+n ?dhan|கிசான் மான்த[னா]|maan?dhan", 3: r"pmfby|fasal bima",
    5: r"mgnrega|\bnrega|vb-?g ram ?g|100 நாள் வேலை|நூறு நாள் வேலை|125 நாள் வேலை|\b1[02][05][- ]days?\b.{0,20}\b(?:work|job|employment|scheme)|\b(?:rural|village) (?:job|work|employment) (?:guarantee|scheme)|ஊரக வேலை", 6: r"vishwakarma|வி(?:ஸ்|ஷ்)வகர்மா", 7: r"pmmvy|matru vandana|மாத்ரு வந்தனா",
    8: r"pmuy|ujjwala|உஜ்வலா", 9: r"sukanya|selvamagal|செல்வமகள்|சுகன்யா", 10: r"\bnmms|means[- ]cum[- ]merit|வருவாய் வழி", 12: r"vay vandana|வய வந்தனா",
    13: r"\bapy\b|atal pension|அடல் ?(?:ஓய்|பென்|பெ)|அடல்", 14: r"pmjjby|jeevan jyoti|ஜீவன் ஜோதி", 15: r"pmsby|suraksha bima|சுரக்ஷா",
    16: r"old age pension|முதியோர் (?:உதவித்தொகை|ஓய்வூதிய)", 17: r"widow'?s? pension|விதவை (?:உதவித்தொகை|ஓய்வூதிய)", 18: r"deserted wi(?:fe|ves) pension|கைவிடப்பட்ட பெண்கள்|கணவர் கைவிட்ட",
    20: r"(?:disability|differently abled) pension|(?:மாற்றுத்திறனாளி|ஊனமுற்றோ)\S* (?:உதவித்தொகை|ஓய்வூதிய|pension)", 21: r"cmupt|uzhavar pathukap+u|உழவர் பாதுகாப்பு",
    22: r"pudhumai penn|புதுமைப் ?பெண்", 23: r"pudhalvan|தமிழ்ப் ?புதல்வ", 25: r"girl child (?:protection|deposit|fixed deposit|scheme)|பெண் குழந்தை(?:கள்)?(?:ப்|த்)? ?(?:பாதுகாப்பு|திட்ட)", 27: r"annan se+r|அண்ணன் ?சீர்",
    26: r"mrmbs|muth?ulakshmi|முத்துலட்சுமி",
}
_ANY_NAME = re.compile("|".join(f"(?:{p})" for p in _NAMES.values()), re.I)
# Words that belong to one scheme without being its name. They count only when no scheme is named.
_TOPICS = {
    7: r"^(?=.*\b(?:pregnan\w*|expecting)\b).*\bcentral (?:government|govt)\b",
    26: r"\bmaternity (?:scheme|benefit|money|assistance|help)|மகப்பேறு (?:உதவி|நிதி|திட்ட)", 25: r"\b50,?000 (?:fixed )?deposit|50,?000 வைப்பு",
    2: r"\bfarmers?\b.{0,40}\b(?:3,?000|old age)\b|\bfarmers?'?s? pension\b|\bpension (?:scheme )?for farmers\b|விவசாயி\S* ?ஓய்வூதிய", 14: r"\b436\b", 15: r"\b20 ?(?:rupees?|rs)\b.{0,20}\b(?:insurance|cover)|\brs\.? ?20\b.{0,20}\b(?:insurance|cover)|20 ரூபாய்.{0,15}காப்பீ",
    8: r"\bfree gas\b|\bgas connection\b|இலவச(?:க்)? ?(?:கேஸ்|எரிவாயு|சிலிண்டர்)|கேஸ் இணைப்பு", 12: r"\bvandana card\b|\b(?:rs\.? ?)?5 lakhs? (?:\w+ )?(?:card|treatment|cover)\b|5 லட்ச\S* (?:\S+ )?(?:அட்டை|card|சிகிச்சை)", 17: r"\b(?:destitute |poor )?widows?\b.{0,40}\b(?:pension|monthly|a month)\b|விதவை\S*.{0,30}(?:மாதம்|உதவி|ஓய்வூதிய)",
    19: r"\bunmarried (?:\w+ )?women\b|திருமண(?:மாகாத|ம் ஆகாத)", 20: r"\b(?:disabled|handicapped)\b.{0,40}\b(?:pension|monthly|a month)\b|\b(?:pension|monthly|money)\b.{0,30}\b(?:disabled|handicapped)\b|ஊனமுற்ற\S*.{0,20}(?:பணம்|உதவி|ஓய்வூதிய)|மாற்றுத்திறன\S*.{0,30}(?:மாதம்|ஓய்வூதிய)",
    11: r"^(?!.*\b(?:bc|mbc|dnc|backward)\b).*?\bpost[- ]?matric|\bsc (?:post[- ]?matric|scholarship)|\b(?:sc|dalit|adi dravidar|scheduled caste)\b.{0,60}\b(?:scholarship|fees?|students?|allowance)\b|\bscholarship\b.{0,40}\b(?:sc|dalit|scheduled caste)\b|(?:ஆதி ?திராவிட|பட்டியல் (?:இன|சாதி|வகுப்)|(?<!பி\.)(?<!பி)(?<!எம்\.)(?<!எம்)(?<!பி\. )எஸ்\.?சி)\S*.{0,40}(?:உதவித்தொகை|மாணவ|கட்டண)",
    24: r"(?<![\u0b80-\u0bff.])பி\.?சி (?:மாணவ|பசங்க)|\b(?:backward class\w*|bc|mbc|dnc|denotified)\b.{0,60}\b(?:scholarship|fees?|students?)\b|\bscholarship\b.{0,40}\b(?:backward|bc|mbc|dnc)\b|பிற்படுத்தப்பட்ட|சீர்மரபின",
    3: r"\bcrop insurance|பயிர்க் ?காப்பீ|பயிர் ?காப்பீ|பயிருக்கு(?:க்)? ?காப்பீ", 4: r"\b(?:drip|sprinkler|micro irrigation)\b|சொட்டு ?நீர்|தெளிப்பு ?நீர்",
}
_PAPERS = re.compile(r"\b(?:documents?|papers)\b|ஆவண", re.I)
_FOR_ME = re.compile(r"\bis there any (?:money|help)\b|(?:கிடைக்குமா|வருமா|தருவார்களா|தொடங்கலாமா|சேரலாமா|பெறலாமா|சேர முடியுமா|வாங்க முடியுமா)\s*[?.]?\s*$|\b(?:can|could|will|would) (?:i|we|he|she|my \w+) (?:get|join|open|have|receive)\b", re.I)
_LONG_NUMBER = re.compile(r"(?<!\d)(?:\d[ -]?){10,}(?!\d)")  # phone, Aadhaar or account number


def named(question: str) -> int | None:
    """The scheme the question names outright; the last one, since people ask after giving background."""
    hits = [(m.end(), i) for i, p in _NAMES.items() for m in re.finditer(p, question, re.I)]
    return max(hits)[1] if hits else None


def topic(question: str) -> int | None:
    """The scheme those words belong to; the last one mentioned, as in "I am SC, can I get the BC scholarship?"."""
    hits = []
    for i, p in _TOPICS.items():
        at = -1
        while m := re.compile(p, re.I).search(question, at + 1):
            at = m.start()
        hits += [(at, i)] if at >= 0 else []
    return max(hits)[1] if hits else None


class BM25:
    def __init__(self, docs: list[list[str]], k1=1.4, b=0.6):
        self.n, self.k1, self.b = len(docs), k1, b
        self.len = np.array([len(d) for d in docs], dtype=float)
        self.avg = self.len.mean()
        self.post: dict[str, list[tuple[int, int]]] = defaultdict(list)
        for i, d in enumerate(docs):
            for t, c in Counter(d).items():
                self.post[t].append((i, c))

    def scores(self, query: list[str]) -> np.ndarray:
        s = np.zeros(self.n)
        for t in set(query):
            hits = self.post.get(t, [])
            idf = math.log(1 + (self.n - len(hits) + 0.5) / (len(hits) + 0.5))
            for i, c in hits:
                s[i] += idf * c * (self.k1 + 1) / (c + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg))
        return s


def _rr(scores: np.ndarray, floor: float = -math.inf) -> np.ndarray:
    """Reciprocal rank of each item; items at or below the floor get nothing."""
    order = np.argsort(-scores, kind="stable")
    out = np.zeros(len(scores))
    out[order] = 1 / (RRF_K + 1 + np.arange(len(scores)))
    out[scores <= floor] = 0
    return out


class Index:
    def __init__(self):
        reg = json.loads((DATA / "schemes.json").read_text(encoding="utf-8"))
        self.schemes = {s["id"]: s for s in reg["schemes"]}
        self.on_hold = {h["id"]: h for h in reg["on_hold"]}
        self.passages = json.loads((DATA / "passages.json").read_text(encoding="utf-8"))
        intents = json.loads((DATA / "intents.json").read_text(encoding="utf-8"))
        self.refusals = {g["id"]: g for g in intents["refusals"]}
        z = np.load(DATA / "index.npz")
        self.pv, self.cv, self.ev, self.labels = z["passages"], z["cards"], z["examples"], z["example_labels"]
        self.is_refusal = np.isin(self.labels, list(self.refusals))
        self.mean = self.ev.mean(0)
        self.centred = self._centre(self.ev)
        self.ids = list(self.schemes)
        self._load_answers(z["asks"], z["ask_answers"])
        name = lambda i: " ".join([self.schemes[i]["name_en"], self.schemes[i]["name_ta"], *self.schemes[i]["aliases"]])  # noqa: E731
        self.bm_p = BM25([tokens(p["text"] + " " + " ".join(name(i) for i in p["schemes"][:2])) for p in self.passages])
        self.bm_c = BM25([tokens(name(i) + " " + self.schemes[i]["benefit_en"] + " " + self.schemes[i]["benefit_ta"]) for i in self.ids])
        # scheme -> positions of its passages
        self.of = {i: np.array([k for k, p in enumerate(self.passages) if i in p["schemes"]]) for i in self.ids}
        self.ex_of = {i: np.flatnonzero(self.labels[:int(z["written"])] == str(i)) for i in self.ids}

    def route(self, question: str, qv: np.ndarray, about_person: bool = False) -> dict | None:
        """A refusal, or None if the question should be answered."""
        if _LONG_NUMBER.search(question):
            return self._refusal("private_data")
        if _STATES.search(question):
            return {"status": "not_covered", "reason": "other_state", **OTHER_STATE}
        for key, h in self.on_hold.items():  # named outright: never leave this to similarity
            if any(n in question.lower() for n in h["names"]):
                return self._refusal(key)
        if key := refuse(question):
            return self._refusal(key)
        if about_person or _FOR_ME.search(question) and (named(question) or topic(question)):  # a person who states their facts and asks "can I get it?" goes to the rules
            return None
        # Compare the three closest examples on each side; one odd neighbour should not decide.
        sims = self.centred @ self._centre(qv)
        top = lambda mask: np.sort(sims[mask])[-3:].mean()  # noqa: E731
        margin = top(self.is_refusal) - top(~self.is_refusal)
        if margin <= 0:
            return None
        short = self.answer(question, self.rank(question, qv)[0][0])
        fit = short[0][0] if short else 0
        if fit >= SURE_ANSWER or margin < CLOSE_CALL and (named(question) or fit >= GOOD_ANSWER):
            return None
        return self._refusal(self.labels[int(np.argmax(np.where(self.is_refusal, sims, -np.inf)))])

    def _load_answers(self, asks: np.ndarray, owner: np.ndarray) -> None:
        self.answers = json.loads((DATA / "answers.json").read_text(encoding="utf-8"))
        self.asks, self.ask_owner = self._centre(asks), owner
        self.files = json.loads((DATA / "sources.json").read_text(encoding="utf-8"))
        self.ask_words = [set(tokens(q)) for a in self.answers for q in a["asks"]]
        seen = Counter(t for k in range(len(self.answers)) for t in set().union(*(self.ask_words[j] for j in np.flatnonzero(owner == k))))
        self.word_value = {t: math.log(1 + len(self.answers) / n) for t, n in seen.items()}

    def answer(self, question: str, scheme: int) -> list[tuple[float, dict]]:
        """The short answers about this scheme, closest first, with how close each is to the question."""
        bare = _ANY_NAME.sub(" ", question)
        bare = re.sub(r"\s+", " ", bare).strip()
        rows = [j for j, k in enumerate(self.ask_owner) if scheme in self.answers[k]["schemes"]]
        if len(bare) < 4 or not rows:
            return []
        near = self.asks @ self._centre(embed([bare], "query")[0])
        words = set(tokens(bare))
        total = sum(self.word_value.get(t, 0) for t in words) or 1
        best: dict[int, float] = {}
        for j in rows:
            score = float(near[j]) + WORD_WEIGHT * sum(self.word_value[t] for t in words & self.ask_words[j]) / total
            best[self.ask_owner[j]] = max(score, best.get(self.ask_owner[j], -1))
        return [(s, self.answers[k]) for k, s in sorted(best.items(), key=lambda x: -x[1])]

    def _quoted(self, a: dict) -> dict:
        f = self.files[a["file"]]
        return {"text_en": a["en"], "text_ta": a["ta"], "document_says": a["quote"], "source_url": f["url"], "source_page": a["page"],
                "date_checked": f["date_checked"], "scheme_ids": a["schemes"]}

    def _centre(self, v: np.ndarray) -> np.ndarray:
        """This model puts all texts close together; removing the mean spreads them out."""
        v = v - self.mean
        return v / np.linalg.norm(v, axis=-1, keepdims=True)

    def _refusal(self, key: str) -> dict:
        g = self.refusals[key]
        if key in self.on_hold:
            h = self.on_hold[key]
            tail_en = f' Official page: {h["url"]}' if h["url"] else ""
            tail_ta = f' அதிகாரப்பூர்வப் பக்கம்: {h["url"]}' if h["url"] else ""
            return {"status": g["status"], "reason": key,
                    "message_en": f'The current rules for {h["name_en"]} are not confirmed. {h["why_en"]}{tail_en}',
                    "message_ta": f'{h["name_ta"]}: தற்போதைய விதிகள் உறுதி செய்யப்படவில்லை. {h["why_ta"]}{tail_ta}'}
        text = {k: g[k] for k in ("message_en", "message_ta") if k in g} or NOT_COVERED
        return {"status": g["status"], "reason": key, **text}

    def rank(self, question: str, qv: np.ndarray, mode: str = "hybrid") -> tuple[list[int], list[int]]:
        """(scheme ids, passage positions), best first. mode: keyword, meaning or hybrid."""
        q = tokens(question)
        best = lambda s, groups: np.array([s[g].max() if len(g) else -1 for g in groups])  # noqa: E731
        passage, scheme = np.zeros(len(self.passages)), np.zeros(len(self.ids))
        if mode in ("keyword", "hybrid"):
            # A weak best match (one common word) should count for less than a scheme's name.
            s, c = self.bm_p.scores(q), self.bm_c.scores(q)
            wp, wc = min(1, s.max() / STRONG_MATCH), min(1, c.max() / STRONG_MATCH)
            passage += KEYWORD_WEIGHT * wp * _rr(s, 0)
            scheme += wp * _rr(best(s, self.of.values()), 0) + wc * _rr(c, 0)
        if mode in ("meaning", "hybrid"):
            s = self.pv @ qv
            passage += _rr(s)
            scheme += _rr(best(s, self.of.values())) + _rr(self.cv @ qv) + _rr(best(self.ev @ qv, self.ex_of.values()))
        name = named(question) or topic(question)
        if name:
            scheme[self.ids.index(name)] = scheme.max() + 1 / RRF_K
        # A passage is lifted by the rank of its best scheme.
        pos = {i: k for k, i in enumerate(self.ids)}
        lift = np.array([max(scheme[pos[i]] for i in p["schemes"]) for p in self.passages])
        return [self.ids[k] for k in np.argsort(-scheme, kind="stable")], list(np.argsort(-(passage + SCHEME_WEIGHT * lift), kind="stable"))

    def search(self, question: str, limit: int = 5, about_person: bool = False) -> dict:
        question = written(question)
        qv = embed([question], "query")[0]
        refusal = self.route(question, qv, about_person)
        if refusal:
            return refusal
        schemes, order = self.rank(question, qv)
        ranked = self.answer(question, schemes[0])
        if _PAPERS.search(question):  # only an answer about documents will do
            ranked = [x for x in ranked if any(_PAPERS.search(q) for q in x[1]["asks"])]
        short = [{**self._quoted(a), "sure": s >= SURE} for s, a in ranked if s >= max(ANSWER_FLOOR, ranked[0][0] - NEAR_TIE)]
        return {
            "status": "answer",
            "named": named(question) or topic(question),
            "schemes": [{"id": i, "name_en": self.schemes[i]["name_en"], "name_ta": self.schemes[i]["name_ta"]} for i in schemes[:3]],
            "answers": short[:2],
            "passages": [{"scheme_ids": p["schemes"], "text": p["text"], "source_url": p["url"], "source_page": p["page"],
                          "date_checked": p["date_checked"], **({"warning": p["warning"]} if "warning" in p else {})} for p in (self.passages[k] for k in order[:limit])],
        }


@lru_cache(maxsize=1)
def index() -> Index:
    return Index()
