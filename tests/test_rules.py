"""Rules: every citation is real, and the edges of each limit behave."""
import json
import re
from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from scheme_assistant.eligibility import check_schemes, files, next_questions, registry
from scheme_assistant.engine import AnyOf
from scheme_assistant.profile import Profile
from scheme_assistant.rules import RULES, seer_window

ROOT = Path(__file__).parent.parent


def verdict(scheme, **facts):
    return check_schemes(Profile(**facts), [scheme])[0]["verdict"]


def conditions():
    for sid, rules in RULES.items():
        for r in rules:
            for c in ([c for route in r.routes for c in route] if isinstance(r, AnyOf) else [r]):
                yield sid, c


def test_every_scheme_has_rules_and_details():
    assert set(RULES) == set(registry()) == set(range(1, 28))


@pytest.mark.parametrize("sid,cond", list(conditions()), ids=lambda x: x if isinstance(x, int) else x.text[:40])
def test_cited_phrase_is_in_the_indexed_document(sid, cond):
    squash = lambda t: re.sub(r"\s+", "", t.lower())  # noqa: E731
    passages = json.loads((ROOT / "scheme_assistant/data/passages.json").read_text(encoding="utf-8"))
    assert cond.source.file in files()
    assert any(squash(cond.source.phrase) in squash(p["text"]) for p in passages if p["file"] == cond.source.file), cond.source


def test_facts_named_by_rules_exist():
    for _, c in conditions():
        assert set(c.facts) <= set(Profile.model_fields)


def test_unknown_facts_never_count_as_a_failure():
    assert all(r["verdict"] == "needs more info" for r in check_schemes(Profile()))


@pytest.mark.parametrize("scheme,facts,want", [
    (12, {"age": 69}, "not eligible"), (12, {"age": 70}, "eligible"),
    (14, {"age": 50, "has_bank_account": True}, "eligible"), (14, {"age": 51, "has_bank_account": True}, "not eligible"),
    (9, {"youngest_daughter_age": 9, "sukanya_accounts_in_family": 0}, "eligible"),
    (9, {"youngest_daughter_age": 9, "sukanya_accounts_in_family": 2}, "not eligible"),
    (21, {"age": 40, "farm_worker_type": "small_farmer", "land_acres": 4, "land_type": "wet", "cultivates_directly": True}, "not eligible"),
    (21, {"age": 40, "farm_worker_type": "small_farmer", "land_acres": 4, "land_type": "dry", "cultivates_directly": True}, "eligible"),
    (17, {"gender": "female", "marital_status": "widowed", "age": 45, "destitute": True, "fixed_assets": 300000}, "needs more info"),
    (17, {"gender": "female", "marital_status": "widowed", "age": 45, "destitute": True, "fixed_assets": 300000, "below_poverty_line": True}, "eligible"),
    (20, {"age": 30, "disability_percent": 40, "unemployed": False, "own_annual_income": 300000}, "eligible"),
    (20, {"age": 30, "disability_percent": 40, "unemployed": False, "own_annual_income": 300001}, "not eligible"),
    (10, {"course": "class_8", "institution": "aided", "annual_family_income": 350000, "class_7_marks": 52, "community": "sc"}, "eligible"),
    (10, {"course": "class_8", "institution": "aided", "annual_family_income": 350000, "class_7_marks": 52, "community": "bc"}, "not eligible"),
    (22, {"gender": "female", "school_6_to_12": "aided", "school_medium": "english"}, "not eligible"),
    (24, {"community": "bc", "course": "diploma", "institution": "government", "annual_family_income": 400000}, "not eligible"),
    (25, {"daughters": 1, "sons": 0, "youngest_daughter_age": 1, "annual_family_income": 90000, "parent_sterilised_before_49": True, "tn_domicile_10_years": True}, "eligible"),
    (23, {"gender": "male", "course": "iti", "school_6_to_12": "government", "recognised_tn_college": True, "first_higher_course": True}, "eligible"),
    # In none of the listed groups: the policy note leaves other low-income groups open.
    (26, {"age": 25, "pregnant_or_new_mother": True, "below_poverty_line": False, "disadvantaged_card": False, "community": "bc",
          "disability_percent": 0, "farmer_scheme_member_or_refugee": False}, "needs more info"),
    (26, {"age": 25, "pregnant_or_new_mother": True, "community": "sc"}, "eligible"),
    (7, {"age": 18, "pregnant_or_new_mother": True, "birth_order": 1, "below_poverty_line": True}, "needs more info"),
])
def test_limits(scheme, facts, want):
    assert verdict(scheme, **facts) == want


def test_annan_seer_window_and_exclusions():
    assert seer_window(60) and seer_window(0) and seer_window(61) is None
    assert seer_window(-20, date(2026, 12, 23)) is True       # wedding on 3 December 2026
    assert seer_window(-100, date(2026, 12, 23)) is False     # before 5 October 2026
    assert seer_window(-1, date(2027, 1, 16)) is False
    ok = dict(getting_married=True, days_to_marriage=30, couple_of_legal_age=True, bride_in_ration_card=True, annual_family_income=250000,
              other_marriage_assistance=False, family_owns_car=False, land_acres=8, land_type="dry", electricity_over_3600_units=False,
              family_government_or_elected=False, gst_business_over_50_lakh=False)
    assert verdict(27, **ok) == "eligible"
    for change in ({"land_type": "wet"}, {"family_owns_car": True}, {"annual_family_income": 250001}, {"family_government_or_elected": True}):
        assert verdict(27, **ok | change) == "not eligible"
    assert verdict(27, **ok | {"family_owns_car": None}) == "needs more info"


def test_overtaken_passages_carry_a_warning():
    passages = json.loads((ROOT / "scheme_assistant/data/passages.json").read_text(encoding="utf-8"))
    old = [p for p in passages if p["schemes"] == [25] and "40 years" in p["text"]]
    assert old and all("49" in p["warning"] for p in old)


def test_reasons_carry_an_official_link():
    r = check_schemes(Profile(age=57), [16])[0]
    assert r["reasons"][0]["sources"][0]["url"].startswith("https://cms.tn.gov.in/")


def test_next_questions_skip_schemes_already_ruled_out():
    q = next_questions(Profile(age=30, gender="male"), limit=10)
    assert not {16, 17, 18, 19, 12, 8, 22} & set(q["schemes_still_open"])
    assert all(x["ask_ta"] for x in q["questions"])


def test_private_or_unknown_fields_are_rejected():
    with pytest.raises(ValidationError):
        Profile(aadhaar="1234")
