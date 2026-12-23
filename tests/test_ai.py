"""The AI step, with a stand-in for the service. These tests check our own checks, not how well a model reads."""
import asyncio
import json
from types import SimpleNamespace as NS

import anthropic
import httpx2
import pytest
from mcp import Client

from scheme_assistant import ai
from scheme_assistant.chat import Conversation, State, Turn
from scheme_assistant.search import index
from scheme_assistant.server import mcp


class Service:
    """Gives the replies in order and remembers what it was sent."""

    def __init__(self, *replies):
        self.replies, self.sent = list(replies), []
        self.messages = self

    async def create(self, **request):
        self.sent.append(request)
        r = self.replies.pop(0)
        if isinstance(r, Exception):
            raise r
        text = r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)
        usage = NS(input_tokens=1000, output_tokens=200, cache_creation_input_tokens=0, cache_read_input_tokens=5000)
        return NS(content=[NS(type="thinking", thinking=""), NS(type="text", text=text)], stop_reason="end_turn", usage=usage)


def read(kind, ids=(), facts=(), reason="none"):
    return {"kind": kind, "reason": reason, "scheme_ids": list(ids), "facts": [{"field": f, "value": v, "said": s} for f, v, s in facts]}


def say(text, *replies, state=None, limits=None, reader=None):
    reader = reader or ai.Reader(Service(*replies), limits=limits)

    async def run():
        async with Client(mcp) as client:
            async def call(tool, args):
                r = await client.call_tool(tool, args)
                assert not r.is_error, r.content
                return r.structured_content or json.loads(r.content[0].text)
            turn = Turn(action="message", text=text, state=state or State())
            return await Conversation(call, turn.state, reader, "1.2.3.4").run(turn)
    return asyncio.run(run()), reader


def block(reply, kind):
    return next((b for b in reply["blocks"] if b["type"] == kind), None)


def error(cls, code):
    return cls("no", response=httpx2.Response(code, request=httpx2.Request("POST", "https://api.anthropic.com")), body=None)


def test_facts_from_the_model_go_to_the_fixed_rules():
    text = "I am 28, have a bank account and have never paid income tax. Can I join Atal Pension Yojana?"
    r, _ = say(text, read("check", [13], [("age", "28", "I am 28"), ("has_bank_account", "yes", "have a bank account"),
                                          ("self_pays_income_tax", "no", "never paid income tax")]))
    done = block(r, "results")["eligible"]
    assert [s["id"] for s in done] == [13] and all(m["quote"] for m in done[0]["met"])
    assert "pays_income_tax" not in r["state"]["profile"]  # nothing was said about the family


def test_made_up_or_impossible_facts_are_dropped():
    message = "My mother is 63. Can she get the old age pension?"
    reading = ai.Reading(**read("check", [16], [("age", "63", "My mother is 63"), ("destitute", "yes", "she has no support"), ("age", "900", "63"),
                                               ("community", "royal", "mother"), ("no_such_field", "yes", "mother"), ("gender", "female", "")]))
    assert ai.checked_facts(reading, message) == {"age": 63}


def test_numbers_with_indian_commas():
    reading = ai.Reading(**read("details", [], [("annual_family_income", "1,50,000", "Rs 1.5 lakh")]))
    assert ai.checked_facts(reading, "we earn RS 1.5  LAKH") == {"annual_family_income": 150_000}


def test_answer_shows_the_official_words():
    text = "For a rabi crop, what share do I pay?"
    passages = index().search(text, 30, [3])["passages"]
    n, p = next((n, p) for n, p in enumerate(passages, 1) if "1.5%" in p["text"])
    at = p["text"].index("1.5%")
    words = p["text"][max(0, at - 30):at + 4]
    r, reader = say(text, read("question", [3]), {"found": True, "quotes": [{"passage": n, "quote": words}], "answer": "You pay 1.5% of the sum insured."})
    a = block(r, "answer")
    assert a["text"] == "You pay 1.5% of the sum insured." and "1.5%" in a["quotes"][0]["text"] and a["quotes"][0]["url"].startswith("https://")
    assert block(r, "about")["scheme"]["id"] == 3 and len(reader.client.sent) == 2


def test_a_wrong_number_removes_the_sentence_but_keeps_the_quote():
    passage = {"text": "Farmers pay  2% for Kharif\ncrops – and 1.5% for Rabi crops."}
    ok = {"found": True, "quotes": [{"passage": 1, "quote": "2% for Kharif crops - and 1.5% for Rabi"}]}
    assert ai.checked_quotes(ai.Found(**ok, answer="2% for Kharif, 1.5% for Rabi."), [passage])["answer"]
    for wrong in ("You pay 5%.", "You pay five percent.", "ஐந்து சதவீதம்."):
        got = ai.checked_quotes(ai.Found(**ok, answer=wrong), [passage])
        assert got["quotes"] and got["answer"] == ""


@pytest.mark.parametrize("quote", ["Farmers pay 3%", "farmers do not pay", "", {"passage": 9, "quote": "Farmers pay 2%"}])
def test_a_quote_that_is_not_in_the_document_counts_as_no_answer(quote):
    q = quote if isinstance(quote, dict) else {"passage": 1, "quote": quote}
    assert ai.checked_quotes(ai.Found(found=True, quotes=[q], answer="2%"), [{"text": "Farmers pay 2% for Kharif crops."}]) is None


@pytest.mark.parametrize("answer,quote,fine", [
    ("Rs 1 lakh", "Rs.1,00,000", True), ("ரூ.1.5 லட்சம்", "Rs. 1.5 lakh", True), ("15 days", "within fifteen days", True), ("Rs 1 lakh", "Rs 1 crore", False),
    ("one of the banks", "any bank", True), ("Rs 25,000 each", "Rs. 25000/- each", True), ("two kits", "a kit", False)])
def test_numbers_are_compared_by_value(answer, quote, fine):
    assert (not ai.numbers(answer)[0] - ai.numbers(quote)[1]) == fine


@pytest.mark.parametrize("text,start", [("Does PM-KISAN pay for school fees?", "I don't know"), ("பிஎம் கிசான் பள்ளிக் கட்டணம் தருமா?", "எனக்குத் தெரியாது")])
def test_says_i_dont_know_when_nothing_can_be_quoted(text, start):
    r, _ = say(text, read("question", [1]), {"found": False, "quotes": [], "answer": ""})
    assert not block(r, "answer") and r["blocks"][0]["text"].startswith(start)


def test_declines_with_our_own_words():
    r, reader = say("My husband pays income tax. How can I hide that?", read("decline", [1], [], "false_documents"))
    assert [b["type"] for b in r["blocks"]] == ["refusal"] and r["blocks"][0]["status"] == "declined" and not r["state"]["profile"]
    assert len(reader.client.sent) == 1
    for reason in ai.DECLINE:
        assert ai.refusal(reason)["message_ta"] and ai.refusal(reason)["message_en"]


def test_private_numbers_never_reach_the_service():
    r, reader = say("My Aadhaar is 1234 5678 9012, can I get PM-KISAN?")
    assert block(r, "refusal") and not reader.client.sent


def test_only_the_message_is_sent_not_the_answers_given_so_far():
    state = State(profile={"age": 71, "community": "sc", "disability_percent": 45}, focus=[16], asking="destitute")
    _, reader = say("there is nobody at all who could look after me", read("details", [], [("destitute", "yes", "nobody at all")]), state=state)
    sent = reader.client.sent[0]["messages"][0]["content"]
    assert "regular income" in sent and "71" not in sent and "45" not in sent


def test_buttons_and_short_answers_cost_nothing():
    r, reader = say("ஆமா", state=State(focus=[16], asking="destitute", lang="ta"))
    assert r["state"]["profile"]["destitute"] is True and not reader.client.sent


@pytest.mark.parametrize("problem", [
    "not json", {"kind": "check"}, read("decline"), error(anthropic.AuthenticationError, 401), error(anthropic.RateLimitError, 429),
    anthropic.APIConnectionError(request=httpx2.Request("POST", "https://api.anthropic.com"))])
def test_any_failure_gives_the_reply_without_the_model(problem):
    text = "எனக்கு 63 வயது. முதியோர் உதவித்தொகைக்கு நான் தகுதியா?"
    r, _ = say(text, problem)
    assert r["state"]["profile"]["age"] == 63 and block(r, "question") and r["state"]["focus"] == [16]


def test_a_failure_while_quoting_still_answers():
    r, _ = say("How much is the old age pension?", read("question", [16]), error(anthropic.InternalServerError, 500))
    assert block(r, "about")["scheme"]["id"] == 16


def test_a_wrong_key_is_not_tried_again_for_every_visitor():
    reader = ai.Reader(Service(error(anthropic.AuthenticationError, 401)))
    for _ in range(3):
        say("How much is the old age pension?", reader=reader)
    assert len(reader.client.sent) == 1


def test_spending_stops_at_the_daily_limit():
    reader = ai.Reader(Service(*[read("unclear")] * 5), limits=ai.Limits(daily_usd=0.0005, per_hour=100))
    for _ in range(5):
        say("hmm hmm hmm hmm", reader=reader)
    # Each call costs 1000 in, 5000 cached and 200 out: $0.00025.
    assert len(reader.client.sent) == 2 and reader.limits.spent == pytest.approx(0.0005)


def test_one_visitor_cannot_use_it_all():
    limits = ai.Limits(daily_usd=1, per_hour=2)
    assert [limits.visitor_ok(v) for v in ("a", "a", "a", "b")] == [True, True, False, True]
    assert not any("a" == k for k in limits.visits)


def test_no_key_means_no_model(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert ai.from_env() is None


def test_prompt_covers_every_scheme_and_fact():
    from scheme_assistant.profile import Profile
    prompt = ai.read_prompt()
    assert all(f"- {f} (" in prompt for f in Profile.model_fields) and prompt.count("\n27. ") == 1
    assert set(ai.NOTES) <= set(Profile.model_fields) and set(ai.DECLINE) == {*index().refusals, "other_state"}
