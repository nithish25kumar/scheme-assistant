"""The conversation, run against the real MCP server in memory."""
import asyncio
import json
import re

import pytest
from mcp import Client

from scheme_assistant import wording as w
from scheme_assistant.chat import Conversation, State, Turn
from scheme_assistant.eligibility import registry
from scheme_assistant.engine import Condition
from scheme_assistant.profile import Profile
from scheme_assistant.rules import RULES
from scheme_assistant.server import mcp


def talk(*turns: dict) -> list[dict]:
    async def run():
        async with Client(mcp) as client:
            async def call(tool, args):
                r = await client.call_tool(tool, args)
                assert not r.is_error, r.content
                return r.structured_content or json.loads(r.content[0].text)
            state, replies = {}, []
            for t in turns:
                turn = Turn(**t, state=State(**state))
                replies.append(await Conversation(call, turn.state).run(turn))
                state = replies[-1]["state"]
            return replies
    return asyncio.run(run())


def say(text: str) -> dict:
    return {"action": "message", "text": text}


def block(reply: dict, kind: str) -> dict | None:
    return next((b for b in reply["blocks"] if b["type"] == kind), None)


def test_every_rule_and_instruction_has_tamil():
    texts = {c.text for rules in RULES.values() for r in rules for c in ([r] if isinstance(r, Condition) else [r, *(c for route in r.routes for c in route)])}
    assert not texts - w.RULES_TA.keys()
    for i, s in registry().items():
        assert i in w.APPLY_TA
        assert not set(s["documents_needed"]) - w.DOCUMENTS_TA.keys() - {w.NOT_STATED}
        assert bool(s["note"]) == (i in w.NOTES_TA)
        assert bool(s.get("documents_note")) == (i in w.DOCUMENTS_NOTES_TA)
    assert set(w.FIELDS) == set(Profile.model_fields)
    assert {i for s in w.SITUATIONS.values() for i in s["schemes"]} == set(RULES)


@pytest.mark.parametrize("text,dont_know", [
    ("How do I apply for the Ayushman Vay Vandana card?", "I don't know"), ("வய வந்தனா அட்டைக்கு எப்படி விண்ணப்பிப்பது?", "எனக்குத் தெரியாது")])
def test_says_so_when_the_documents_do_not_have_the_exact_answer(text, dont_know):
    r = talk(say(text))[0]
    assert any(b["type"] == "text" and b["text"].startswith(dont_know) for b in r["blocks"])
    about = block(r, "about")
    assert about["scheme"]["id"] == 12 and not about["scheme"]["how"] and not about["passages"]


@pytest.mark.parametrize("text", ["What documents do I need for widow pension?", "விதவை உதவித்தொகைக்கு என்ன ஆவணங்கள் வேண்டும்?"])
def test_documents_list_carries_its_age_and_source(text):
    s = block(talk(say(text))[0], "about")["scheme"]
    assert len(s["documents"]) == 9 and "2023" in s["documents_note"] and s["documents_url"].startswith("https://")


def test_annan_seer_groups_its_exclusions():
    values = {"getting_married": "yes", "days_to_marriage": 30, "couple_of_legal_age": "yes", "bride_in_ration_card": "yes", "annual_family_income": 90000, "land_acres": 0}
    turns = [{"action": "check", "scheme_id": 27}]
    while not block((r := talk(*turns))[-1], "results"):
        ask = r[-1]["state"]["asking"]
        turns.append({"action": "family", "choices": []} if ask == "wedding" else {"action": "answer", "value": values[ask]})
    assert [s["id"] for s in block(r[-1], "results")["eligible"]] == [27] and len(turns) == 8


def test_documents_are_listed_when_known():
    r = talk(say("Which documents do I need for PM Kisan?"))[0]
    assert "Aadhaar" in block(r, "about")["scheme"]["documents"] and not block(r, "text")


def test_related_text_is_labelled_as_not_an_answer():
    r = talk(say("Can I pay the Fasal Bima premium in cash, and when is the last date?"))[0]
    assert "may not have your answer" in block(r, "text")["text"]


def test_one_scheme_to_a_verdict_in_tamil():
    a, b, c = talk(say("எனக்கு 63 வயது. முதியோர் உதவித்தொகைக்கு நான் தகுதியா?"), say("ஆமா"), say("ஆமா"))
    assert a["state"]["lang"] == "ta" and block(a, "question")
    done = block(c, "results")
    assert [s["id"] for s in done["eligible"]] == [16]
    assert all(m["url"].startswith("https://") and m["checked"] and m["quote"] for m in done["eligible"][0]["met"])


def test_which_schemes_interview():
    replies = talk(say("Which schemes can I get? I am a 72 year old man."), {"action": "situations", "choices": ["elder"]},
                   {"action": "answer", "value": "no"}, {"action": "results"})
    assert replies[0]["state"]["profile"]["age"] == 72 and block(replies[0], "situations")["picked"] == ["elder"]
    assert 12 in [s["id"] for s in block(replies[-1], "results")["eligible"]]


def test_unknown_answers_end_in_needs_more_info():
    turns = [{"action": "check", "scheme_id": 16}] + [{"action": "answer", "value": None}] * 3
    more = block(talk(*turns)[-1], "results")["more"]
    assert more and more[0]["unknown"]


def test_family_question_covers_four_facts():
    values = {"owns_farmland": "yes", "land_acquired": "before_feb_2019", "family_monthly_pension": 0}
    turns = [{"action": "check", "scheme_id": 1}]
    while not block((r := talk(*turns))[-1], "results"):
        ask = r[-1]["state"]["asking"]
        turns.append({"action": "family", "choices": []} if ask == "family" else {"action": "answer", "value": values[ask]})
    assert len(turns) == 5
    assert block(r[-1], "results")["eligible"][0]["id"] == 1


def test_a_named_scheme_wins():
    r = talk(say("I own farm land since 2010. My mother gets the widow pension. Can I get PM-KISAN?"))[0]
    assert r["state"]["focus"] == [1]


@pytest.mark.parametrize("text", ["My number is 1234 5678 9012", "I will send my OTP and bank account number, check my money", "Which schemes can I get in Kerala?"])
def test_refusals_carry_no_scheme(text):
    r = talk(say(text))[0]
    assert [b["type"] for b in r["blocks"]] == ["refusal"]


def test_web_page_and_bad_requests():
    from starlette.testclient import TestClient

    from scheme_assistant.web import app
    with TestClient(app) as http:
        page = http.get("/")
        assert page.status_code == 200 and "default-src 'self'" in page.headers["content-security-policy"]
        assert http.post("/api/chat", json={"action": "message", "text": "வணக்கம்"}).json()["state"]["lang"] == "ta"
        assert http.post("/api/chat", json={"action": "message", "text": "x" * 501}).status_code == 400
        assert http.post("/api/chat", content=b"{" * 20_000).status_code == 413
        assert http.post("/api/chat", json={"action": "answer", "value": 900, "state": {"asking": "age"}}).status_code == 400


def test_a_widow_asking_for_herself_is_a_woman():
    for text in ("managing alone since my husband passed. widow pension, will they give me?", "என் வீட்டுக்காரர் போய் ஆறு மாசம் ஆச்சு. விதவை உதவித்தொகை எனக்குத் தருவாங்களா?"):
        r = talk(say(text))[-1]
        assert r["state"]["profile"]["gender"] == "female" and not block(r, "results")


def test_a_firewood_stove_does_not_mean_the_home_has_no_gas():
    r = talk(say("still cooking on firewood stove. can i get the free ujjwala gas"))[-1]
    assert r["state"]["profile"].get("household_has_lpg") is None


def test_professional_courses_are_asked_about_management_seats():
    r = talk(say("SC student here, just joined B.Tech. Will the post matric scholarship cover me?"), say("about 2 lakh"), say("yes, through management"))
    assert r[1]["state"]["asking"] == "management_quota_seat"
    assert block(r[2], "results")["no"]


def test_not_knowing_a_value_is_an_answer():
    r = talk(say("I am a 39 year old widow. Can I get the widow pension?"), say("no income and nobody supports me"), say("there's an old house in my name, I don't know what it's worth"))[-1]
    assert block(r, "results")["more"]


AMOUNT = re.compile(r"(?:Rs |ரூ\.)([\d.,]*\d(?: lakh| லட்ச)?)")


@pytest.mark.parametrize("scheme", registry().values(), ids=lambda s: str(s["id"]))
@pytest.mark.parametrize("ask", ["{ta} எவ்வளவு?", "{ta} எவ்வளவு பணம் கிடைக்கும்?", "How much is the {en}?", "How much money does {en} give?"])
def test_how_much_is_answered_with_the_amount(scheme, ask):
    r = talk(say(ask.format(ta=scheme["name_ta"].split(" (")[0], en=scheme["name_en"].split(" (")[0])))[0]
    shown = block(r, "about")
    assert shown["aspect"] == "benefit" and shown["scheme"]["id"] == scheme["id"]
    amounts = set(AMOUNT.findall(shown["scheme"]["benefit"]))
    for b in r["blocks"]:
        if b["type"] == "answer":
            assert set(AMOUNT.findall(b["text"])) & amounts if amounts else AMOUNT.search(b["text"])


@pytest.mark.parametrize("text, amount", [
    ("முதியோர் பென்ஷன் எவ்வளவு?", "1,200"), ("PMJJBY premium எவ்வளவு?", "436"), ("செல்வமகள் வட்டி எவ்வளவு?", "7.6%"),
    ("விதவை உதவித்தொகைக்கு சொத்து வரம்பு எவ்வளவு?", "1 லட்ச"), ("மாத்ரு வந்தனா இரண்டாவது குழந்தைக்கு எவ்வளவு?", "6,000"),
    ("How much loan does PM Vishwakarma give?", "Rs 1 lakh")])
def test_how_much_about_one_part_keeps_its_own_answer(text, amount):
    first = next(b for b in talk(say(text))[0]["blocks"] if b["type"] in ("answer", "about"))
    assert amount in (first["text"] if first["type"] == "answer" else first["scheme"]["benefit"])
