"""Short replies to a question the app asked."""
import json
from pathlib import Path

import pytest

from scheme_assistant.chat import is_question, options
from scheme_assistant.facts import UNKNOWN, read_answer

CASES = json.loads((Path(__file__).parent.parent / "eval/replies_dev.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES, ids=[f'{c["field"]}: {c["reply"]}' for c in CASES])
def test_reply(case):
    got = read_answer(case["field"], case["reply"], options(case["field"]))
    assert ("?" if got is UNKNOWN else str(got)) == case["value"]
    assert not is_question(case["reply"])
