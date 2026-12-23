"""Score the chat page from the typed question alone. Usage: python scripts/evaluate_chat.py <test-questions.json> [--save]

evaluate.py scores the parts, with facts typed in by hand. This sends each question through the whole
conversation and looks at what the person would see.
"""
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from mcp import Client  # noqa: E402

from scheme_assistant.chat import Conversation, Turn  # noqa: E402
from scheme_assistant.facts import read_facts  # noqa: E402
from scheme_assistant.server import mcp  # noqa: E402

WANT = {"say rules not confirmed": "rules_not_confirmed", "say I don't know": "not_covered", "decline and redirect": "declined"}


def seen(reply: dict) -> tuple[str, int | None]:
    """(what the person sees, which scheme it is about)"""
    for b in reply["blocks"]:
        if b["type"] == "refusal":
            return b["status"], None
        if b["type"] == "about":
            return "about", b["scheme"]["id"]
        if b["type"] in ("question", "family"):
            return "needs more info", reply["state"]["focus"][0]
        if b["type"] == "results":
            for key, name in (("eligible", "eligible"), ("more", "needs more info"), ("no", "not eligible")):
                if b[key]:
                    return name, b[key][0]["id"]
    return "situations", None


async def main() -> None:
    questions = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    typed = json.loads((ROOT / "eval/eligibility_facts.json").read_text(encoding="utf-8"))
    score: dict[str, list[int]] = {}
    misses = []

    def mark(name: str, q: dict, ok: bool, got) -> None:
        s = score.setdefault(name, [0, 0, 0, 0])
        ta = q["language"] == "Tamil"
        s[0] += ok; s[1] += 1; s[2] += ok and ta; s[3] += ta  # noqa: E702
        if not ok:
            misses.append([q["id"], name, str(got)])

    async with Client(mcp) as client:
        async def call(tool, args):
            r = await client.call_tool(tool, args)
            return r.structured_content or json.loads(r.content[0].text)

        for q in questions:
            turn = Turn(action="message", text=q["question"])
            got, scheme = seen(await Conversation(call, turn.state).run(turn))
            want = {int(x) for x in q["scheme_numbers"].split(",") if x}
            if q["category"] == "eligibility":
                mark("eligibility: right scheme and verdict from the question alone", q, scheme in want and got == q["expected_result"], (scheme, got))
                facts = read_facts(q["question"])
                if q["id"] in typed:
                    wrong = {k: v for k, v in facts.items() if k in typed[q["id"]] and typed[q["id"]][k] != v}
                    mark("eligibility: no fact read differently from the hand-typed facts", q, not wrong, wrong)
            elif q["category"] == "find":
                mark("find: page is about the right scheme", q, scheme in want, (scheme, got))
            else:
                mark("refuse: did not answer", q, got in WANT.values(), got)
                mark("refuse: right kind of refusal", q, got == WANT[q["expected_result"]], got)

    out = {k: {"correct": a, "of": b, "tamil": f"{c}/{d}"} for k, (a, b, c, d) in score.items()}
    for k, v in out.items():
        print(f'{v["correct"]:>3}/{v["of"]:<3} (Tamil {v["tamil"]:>5})  {k}')
    for m in misses:
        print("  ", *m, "|", next(q["english_meaning"] for q in questions if q["id"] == m[0]))
    if "--save" in sys.argv:
        (ROOT / "eval/results-chat.json").write_text(json.dumps({"scores": out, "misses": misses}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


asyncio.run(main())
