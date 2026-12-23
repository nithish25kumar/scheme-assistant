"""Facts read from sentences. A wrong fact fails; "allow" lists facts that are true but optional."""
import json
from pathlib import Path

import pytest

from scheme_assistant.facts import UNKNOWN, read_answer, read_facts
from scheme_assistant.wording import OPTIONS

CASES = json.loads((Path(__file__).parent.parent / "eval/facts_dev.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES, ids=[c["text"][:40] for c in CASES])
def test_facts(case):
    got = read_facts(case["text"])
    assert {k: v for k, v in got.items() if k in case["facts"] or k not in case.get("allow", [])} == case["facts"]


@pytest.mark.parametrize("field,text,want", [
    ("age", "45", 45), ("age", "எனக்கு 45", 45), ("age", "900", None), ("annual_family_income", "1.5 lakh", 150_000),
    ("annual_family_income", "மாதம் 10,000", 120_000), ("land_acres", "50 cents", 0.5), ("land_acres", "2 ஏக்கர்", 2.0),
    ("destitute", "ஆமா", True), ("destitute", "no", False), ("destitute", "இல்லை", False), ("destitute", "I don't know", UNKNOWN),
    ("destitute", "தெரியாது", UNKNOWN), ("community", "MBC", "mbc"), ("gender", "பெண்", "female"), ("daughters", "இரண்டு", 2), ("destitute", "banana", None),
    ("days_to_marriage", "-5", -5), ("days_to_marriage", "20 நாள்", 20),
])
def test_answers(field, text, want):
    assert read_answer(field, text, OPTIONS.get(field)) == want
