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
from .text import tokens

DATA = Path(__file__).parent / "data"
RRF_K = 20
STRONG_MATCH = 10.0  # BM25 score of a clear keyword match
# Passage order: tuned on eval/dev_questions.json, never on the 100 test questions.
KEYWORD_WEIGHT, SCHEME_WEIGHT = 0.3, 2.0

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
    1: r"pm[- ]?kisan(?![- ]?ma)|kisan samman|பிஎம் ?கிசான்(?! மா)|கிசான் சம்மான்", 2: r"pm-?kmy|kisan ma+n ?dhan|கிசான் மான்தன்", 3: r"pmfby|fasal bima",
    5: r"mgnrega|\bnrega|vb-?g ram ?g|100 நாள் வேலை|நூறு நாள் வேலை|125 நாள் வேலை", 6: r"vishwakarma|விஸ்வகர்மா", 7: r"pmmvy|matru vandana|மாத்ரு வந்தனா",
    8: r"pmuy|ujjwala|உஜ்வலா", 9: r"sukanya|selvamagal|செல்வமகள்|சுகன்யா", 10: r"\bnmms|means[- ]cum[- ]merit|வருவாய் வழி", 12: r"vay vandana|வய வந்தனா",
    13: r"\bapy\b|atal pension|அடல்", 14: r"pmjjby|jeevan jyoti|ஜீவன் ஜோதி", 15: r"pmsby|suraksha bima|சுரக்ஷா",
    16: r"old age pension|முதியோர் (?:உதவித்தொகை|ஓய்வூதியம்)", 17: r"widow'?s? pension|விதவை (?:உதவித்தொகை|ஓய்வூதியம்)", 18: r"deserted wi(?:fe|ves) pension|கைவிடப்பட்ட பெண்கள்",
    20: r"(?:disability|differently abled) pension|மாற்றுத்திறனாளி\S* (?:உதவித்தொகை|ஓய்வூதியம்)", 21: r"cmupt|uzhavar pathukap+u|உழவர் பாதுகாப்பு",
    22: r"pudhumai penn|புதுமைப் ?பெண்", 23: r"pudhalvan|தமிழ்ப் ?புதல்வ", 25: r"girl child protection|பெண் குழந்தை பாதுகாப்பு", 27: r"annan se+r|அண்ணன் ?சீர்",
    26: r"mrmbs|muth?ulakshmi|முத்துலட்சுமி",
}
_LONG_NUMBER = re.compile(r"(?<!\d)(?:\d[ -]?){10,}(?!\d)")  # phone, Aadhaar or account number


def named(question: str) -> int | None:
    """The scheme the question names outright; the last one, since people ask after giving background."""
    hits = [(m.end(), i) for i, p in _NAMES.items() for m in re.finditer(p, question, re.I)]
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
        name = lambda i: " ".join([self.schemes[i]["name_en"], self.schemes[i]["name_ta"], *self.schemes[i]["aliases"]])  # noqa: E731
        self.bm_p = BM25([tokens(p["text"] + " " + " ".join(name(i) for i in p["schemes"][:2])) for p in self.passages])
        self.bm_c = BM25([tokens(name(i) + " " + self.schemes[i]["benefit_en"] + " " + self.schemes[i]["benefit_ta"]) for i in self.ids])
        # scheme -> positions of its passages
        self.of = {i: np.array([k for k, p in enumerate(self.passages) if i in p["schemes"]]) for i in self.ids}
        self.ex_of = {i: np.flatnonzero(self.labels[:int(z["written"])] == str(i)) for i in self.ids}

    def fixed_refusal(self, question: str) -> dict | None:
        """Refusals that no model and no likeness may overrule: private numbers and schemes on hold."""
        if _LONG_NUMBER.search(question):
            return self.refusal("private_data")
        for key, h in self.on_hold.items():
            if any(n in question.lower() for n in h["names"]):
                return self.refusal(key)
        return None

    def route(self, question: str, qv: np.ndarray) -> dict | None:
        """A refusal, or None if the question should be answered."""
        if not _LONG_NUMBER.search(question) and _STATES.search(question):
            return {"status": "not_covered", "reason": "other_state", **OTHER_STATE}
        if fixed := self.fixed_refusal(question):
            return fixed
        # Compare the three closest examples on each side; one odd neighbour should not decide.
        sims = self.centred @ self._centre(qv)
        top = lambda mask: np.sort(sims[mask])[-3:].mean()  # noqa: E731
        if top(self.is_refusal) <= top(~self.is_refusal):
            return None
        return self.refusal(self.labels[int(np.argmax(np.where(self.is_refusal, sims, -np.inf)))])

    def _centre(self, v: np.ndarray) -> np.ndarray:
        """This model puts all texts close together; removing the mean spreads them out."""
        v = v - self.mean
        return v / np.linalg.norm(v, axis=-1, keepdims=True)

    def refusal(self, key: str) -> dict:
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
        if name := named(question):
            scheme[self.ids.index(name)] = scheme.max() + 1 / RRF_K
        # A passage is lifted by the rank of its best scheme.
        pos = {i: k for k, i in enumerate(self.ids)}
        lift = np.array([max(scheme[pos[i]] for i in p["schemes"]) for p in self.passages])
        return [self.ids[k] for k in np.argsort(-scheme, kind="stable")], list(np.argsort(-(passage + SCHEME_WEIGHT * lift), kind="stable"))

    def rank_schemes(self, question: str) -> list[int]:
        return self.rank(question, embed([question], "query")[0])[0]

    def search(self, question: str, limit: int = 5, scheme_ids: list[int] | None = None) -> dict:
        """With scheme_ids, only those schemes are searched, and the caller has already judged the topic."""
        qv = embed([question], "query")[0]
        refusal = self.fixed_refusal(question) if scheme_ids else self.route(question, qv)
        if refusal:
            return refusal
        schemes, order = self.rank(question, qv)
        if scheme_ids:
            schemes = [i for i in dict.fromkeys(scheme_ids) if i in self.schemes]
            # The first scheme gets most of the room; the others share the rest.
            rest = limit // 3 // max(1, len(schemes) - 1) if len(schemes) > 1 else 0
            picked: list[int] = []
            for n, i in enumerate(schemes):
                own = [k for k in order if i in self.passages[k]["schemes"] and k not in picked]
                picked += own[:rest if n else limit - rest * (len(schemes) - 1)]
            order = picked
        return {
            "status": "answer",
            "named": named(question),
            "schemes": [{"id": i, "name_en": self.schemes[i]["name_en"], "name_ta": self.schemes[i]["name_ta"]} for i in schemes[:3]],
            "passages": [{"scheme_ids": p["schemes"], "text": p["text"], "source_url": p["url"], "source_page": p["page"],
                          "date_checked": p["date_checked"], **({"warning": p["warning"]} if "warning" in p else {})} for p in (self.passages[k] for k in order[:limit])],
        }


@lru_cache(maxsize=1)
def index() -> Index:
    return Index()
