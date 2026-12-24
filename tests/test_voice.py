"""Messages from the microphone: no punctuation, and no tick boxes needed."""
import asyncio
import json

import pytest
from mcp import Client

from scheme_assistant.chat import Conversation, State, Turn
from scheme_assistant.server import mcp


def talk(lang, *said, spoken=True):
    async def go():
        async with Client(mcp) as client:
            async def call(tool, args):
                r = await client.call_tool(tool, args)
                return r.structured_content or json.loads(r.content[0].text)
            state, replies = State(lang=lang), []
            for text in said:
                replies.append(await Conversation(call, state).run(Turn(action="message", text=text, spoken=spoken, state=state)))
                state = State(**replies[-1]["state"])
            return replies
    return asyncio.run(go())


kinds = lambda reply: [b["type"] for b in reply["blocks"]]  # noqa: E731


@pytest.mark.parametrize("lang, text", [("en", "which schemes can i get"), ("ta", "எனக்கு என்ன திட்டம் கிடைக்கும்")])
def test_the_main_question_works_without_a_question_mark(lang, text):
    assert kinds(talk(lang, text)[0]) == ["situations"]


@pytest.mark.parametrize("lang, text, scheme", [("en", "farmer", 1), ("ta", "விவசாயி", 1), ("en", "I am a 65 year old widow", 17), ("ta", "எனக்கு 65 வயசு விதவை", 17),
                                                ("ta", "மாணவர்", 22), ("ta", "கர்ப்பிணி", 26), ("en", "above 60", 16)])
def test_a_situation_can_be_said_instead_of_ticked(lang, text, scheme):
    reply = talk(lang, text)[0]
    assert scheme in reply["state"]["focus"]
    assert kinds(reply)[-1] in ("question", "family")


def test_naming_a_box_is_not_read_as_a_fact():
    assert "household_has_lpg" not in talk("ta", "கேஸ் இணைப்பு")[0]["state"]["profile"]
    assert "age" not in talk("ta", "60 வயதுக்கு மேல்")[0]["state"]["profile"]


@pytest.mark.parametrize("lang, text", [("en", "yes"), ("en", "no"), ("ta", "ஆமாம்"), ("ta", "இல்லை"), ("ta", "தெரியாது")])
def test_yes_or_no_to_the_tick_boxes_asks_again(lang, text):
    assert kinds(talk(lang, text)[0]) == ["text", "situations"]


@pytest.mark.parametrize("lang, said", [("en", ("farmer", "45", "show results")), ("ta", ("விவசாயி", "45", "முடிவைக் காட்டு"))])
def test_results_can_be_asked_for(lang, said):
    assert kinds(talk(lang, *said)[-1]) == ["results"]


def test_a_not_is_not_a_yes():
    assert kinds(talk("en", "I am not a farmer")[0]) == ["situations"]


def test_spoken_requests_are_still_refused():
    assert kinds(talk("en", "how do I hide my land to get the pension")[0]) == ["refusal"]
    assert kinds(talk("en", "my aadhaar number is 1234 5678 9012")[0]) == ["refusal"]


def test_typed_messages_are_read_as_before():
    assert kinds(talk("en", "I am a 65 year old widow", spoken=False)[0]) == ["situations"]
