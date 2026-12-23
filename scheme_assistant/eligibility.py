"""Runs the rules for one or all schemes and attaches the official source to each reason."""
from __future__ import annotations

import json
from collections import Counter
from functools import lru_cache

from .engine import Source, check
from .profile import Profile, question, with_implied
from .rules import RULES
from .search import DATA


@lru_cache(maxsize=1)
def registry() -> dict[int, dict]:
    return {s["id"]: s for s in json.loads((DATA / "schemes.json").read_text(encoding="utf-8"))["schemes"]}


@lru_cache(maxsize=1)
def files() -> dict[str, dict]:
    return json.loads((DATA / "sources.json").read_text(encoding="utf-8"))


def _source(s: Source) -> dict:
    return {"url": files()[s.file]["url"], "date_checked": files()[s.file]["date_checked"], "document_says": s.phrase}


def _ids(scheme_ids: list[int] | None) -> list[int]:
    if not scheme_ids:
        return list(RULES)
    unknown = [i for i in scheme_ids if i not in RULES]
    if unknown:
        raise ValueError(f"Unknown scheme id {unknown}. Ids run from 1 to {max(RULES)}.")
    return list(dict.fromkeys(scheme_ids))


def check_schemes(profile: Profile, scheme_ids: list[int] | None = None) -> list[dict]:
    profile, out = with_implied(profile), []
    for i in _ids(scheme_ids):
        r, s = check(RULES[i], profile), registry()[i]
        item = {"scheme_id": i, "name_en": s["name_en"], "name_ta": s["name_ta"], "verdict": r["verdict"]}
        if r["verdict"] == "not eligible":
            item["reasons"] = [{"rule_not_met": f["rule"], "sources": [_source(x) for x in f["sources"]]} for f in r["failed"]]
        else:
            item["rules_met"] = [{"rule": c.text, "source": _source(c.source)} for c in r["met"]]
        if r["unknown"]:
            item["still_unknown"] = [c.text for c in r["unknown"]]
            item["ask_next"] = [question(f) for f in r["missing_facts"]]
        if r["confirm_before_applying"]:
            item["confirm_before_applying"] = [c.text for c in r["confirm_before_applying"]]
        if s["note"]:
            item["note"] = s["note"]
        out.append(item)
    order = {"eligible": 0, "needs more info": 1, "not eligible": 2}
    return sorted(out, key=lambda x: order[x["verdict"]]) if not scheme_ids else out


def next_questions(profile: Profile, scheme_ids: list[int] | None = None, limit: int = 5) -> dict:
    """The unknown facts that would settle the most schemes still open."""
    profile = with_implied(profile)
    results = {i: check(RULES[i], profile) for i in _ids(scheme_ids)}
    still_open = [i for i, r in results.items() if r["verdict"] == "needs more info"]
    count = Counter(f for i in still_open for f in results[i]["missing_facts"])
    fields = list(Profile.model_fields)
    ranked = sorted(count, key=lambda f: (-count[f], fields.index(f)))
    return {
        "schemes_still_open": still_open,
        "questions": [{**question(f), "helps_decide": [i for i in still_open if f in results[i]["missing_facts"]]} for f in ranked[:limit]],
    }
