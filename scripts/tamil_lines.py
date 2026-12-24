"""Every Tamil sentence the chat page can read aloud. All of them are fixed text, so they can be recorded beforehand."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scheme_assistant import search, wording as w  # noqa: E402
from scheme_assistant.chat import TEXT, Profile, options  # noqa: E402
from scheme_assistant.profile import question  # noqa: E402

PACKAGE = ROOT / "scheme_assistant"
# The words of the page itself that aloud() in app.js can read.
PAGE_KEYS = ("docs", "noHow", "rules", "onScreen", "yesH", "moreH", "missing", "nothing", "yes", "more", "no", "confirm", "guide")


def sentences(text: str) -> list[str]:
    """The same split as pieces() in voice.js. A clip is found by the exact words, so the two must agree."""
    parts = re.sub(r"([.?!;:])\s+", r"\1\n", text).split("\n")
    return [p for p in (re.sub(r"\.$", "", re.sub(r"\s+", " ", x).strip()) for x in parts) if p]


def page_words() -> list[str]:
    js = (PACKAGE / "static/app.js").read_text(encoding="utf-8")
    tamil = js[js.index("  ta: {"):js.index("const $ =")]
    return [re.search(rf'\b{k}: "([^"]*)"', tamil)[1] for k in PAGE_KEYS]


def texts() -> list[str]:
    data = lambda f: json.loads((PACKAGE / "data" / f).read_text(encoding="utf-8"))  # noqa: E731
    schemes = data("schemes.json")["schemes"]
    names = [s["name_ta"] for s in schemes]
    out = page_words()
    for _, ta in TEXT.values():
        out += [ta.format(name=n) for n in names] if "{name}" in ta else [ta]
    out += [question(f)["ask_ta"] for f in Profile.model_fields]
    for f in Profile.model_fields:
        out += [ta for _, ta in (options(f) or {}).values()]
    for (_, ask), opts in w.GROUPS.values():
        out += [ask, *(ta for _, ta in opts.values())]
    out += [s["ta"] for s in w.SITUATIONS.values()]
    out += names + [s["benefit_ta"] for s in schemes]
    for table in (w.RULES_TA, w.APPLY_TA, w.DOCUMENTS_TA, w.DOCUMENTS_NOTES_TA):
        out += table.values()
    out += [a["ta"] for a in data("answers.json")]
    ix = search.index()
    out += [ix._refusal(k)["message_ta"] for k in ix.refusals]
    out += [search.NOT_COVERED["message_ta"], search.OTHER_STATE["message_ta"]]
    return out


def lines() -> list[str]:
    return list(dict.fromkeys(s for t in texts() for s in sentences(t)))
