"""The short answers: each must rest on the words of a saved document, and be found from everyday wording."""
import json
from pathlib import Path

import pytest

from scheme_assistant.numbers import digits
from scheme_assistant.search import index
from scheme_assistant.sorting import by_facts, personal_yes_no, refuse

DATA = Path(__file__).parent.parent / "scheme_assistant/data"
ANSWERS = json.loads((DATA / "answers.json").read_text(encoding="utf-8"))
SCRIPT = "\u0b80", "\u0bff"


def document_text(file: str, scheme: int) -> str:
    """The passages of one document joined again; neighbours share 30 words."""
    pages: dict = {}
    for p in index().passages:
        if p["file"] == file and scheme in p["schemes"]:
            key = (p["page"], tuple(p["schemes"]))
            words = p["text"].split()
            pages[key] = pages[key] + words[30:] if key in pages else words
    return " \n ".join(" ".join(w) for w in pages.values())


@pytest.mark.parametrize("a", ANSWERS, ids=[a["id"] for a in ANSWERS])
def test_every_answer_quotes_its_document(a):
    assert a["quote"] in document_text(a["file"], a["schemes"][0])
    assert any(SCRIPT[0] <= ch <= SCRIPT[1] for ch in a["ta"]) and a["en"] and len(a["asks"]) >= 2


@pytest.mark.parametrize("question,scheme,answer", [
    ("What is the least I can deposit in Sukanya in a year?", 9, "9.1"),
    ("விஸ்வகர்மா கடனுக்கு எத்தனை சதவீதம் வட்டி?", 6, "6.3"),
    ("Do I need a medical test for PMJJBY?", 14, "14.5"),
    ("வய வந்தனா அட்டைக்கு வருமான வரம்பு உண்டா?", 12, "12.3"),
])
def test_finds_the_short_answer(question, scheme, answer):
    assert index().answer(question, scheme)[0][1]["id"] == answer
    found = index().search(question)
    assert found["schemes"][0]["id"] == scheme and found["answers"][0]["source_url"].startswith("https://")


@pytest.mark.parametrize("text,kind", [
    ("How do I hide my land to get the pension?", "false_documents"), ("என் விண்ணப்பம் எந்த நிலையில் உள்ளது?", "account_status"),
    ("The clerk is asking Rs 300 to sign my form", "bribe"), ("Fill in the form for me", "do_it_for_me"),
    ("What happens if I give wrong details?", None), ("Do I need land to get the pension?", None), ("How do I check the status of my application?", None),
    ("முதலமைச்சர் பெண் குழந்தை பாதுகாப்புத் திட்டம்", None), ("What is the monthly amount for a woman whose husband left her?", None),
])
def test_plain_refusals(text, kind):
    assert refuse(text) == kind


def test_yes_or_no_questions_about_the_person():
    assert personal_yes_no("I am 40. Can I join?", {"age": 40})
    assert not personal_yes_no("I am 40. How much do I pay?", {"age": 40})
    assert not personal_yes_no("Can a widow get it?", {})


def test_the_facts_point_to_a_pension():
    assert by_facts("Can I get a monthly pension?", {"disability_percent": 50}) == 20
    assert by_facts("Can I get a monthly pension?", {"marital_status": "widowed"}) == 17
    assert by_facts("How do I get a loan?", {"age": 70}) is None


@pytest.mark.parametrize("text,plain", [("sixty five years old", "65 years old"), ("one and a half acres", "1.5 acres"), ("அறுபத்தைந்து வயது", "65 வயது"),
                                        ("எட்டாம் வகுப்பு", "8-ம் வகுப்பு"), ("no one at home", "no one at home")])
def test_numbers_in_words(text, plain):
    assert digits(text) == plain
