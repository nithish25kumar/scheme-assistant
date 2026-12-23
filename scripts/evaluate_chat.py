"""Score the chat page from the typed question alone. Usage: python scripts/evaluate_chat.py <test-questions.json> [--save] [--ai] [--replies FILE]

--ai reads the questions with the AI model (needs ANTHROPIC_API_KEY, costs a few cents). A question the model
could not handle is counted as it came out and listed, so that a fallback never passes for the model's work.
--replies saves every full reply, to check the answers by reading them.
evaluate.py scores the parts, with facts typed in by hand. This sends each question through the whole
conversation and looks at what the person would see.
"""
import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from mcp import Client  # noqa: E402

from scheme_assistant import ai  # noqa: E402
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
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("questions", type=Path)
    ap.add_argument("--save", action="store_true")
    ap.add_argument("--ai", action="store_true")
    ap.add_argument("--replies", type=Path)
    args = ap.parse_args()
    questions = json.loads(args.questions.read_text(encoding="utf-8"))
    reader = ai.from_env() if args.ai else None
    if args.ai and not reader:
        sys.exit("Set ANTHROPIC_API_KEY first.")
    if reader:
        reader.limits = ai.Limits(daily_usd=1.00, per_hour=10_000)  # one dollar at most for a run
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

        gate = asyncio.Semaphore(4 if reader else 1)
        fell_back = []

        async def ask(q: dict) -> dict:
            async with gate:
                turn = Turn(action="message", text=q["question"])
                talk = Conversation(call, turn.state, reader)
                reply = await talk.run(turn)
                if talk.fell_back:
                    fell_back.append(q["id"])
                return reply

        replies = await asyncio.gather(*map(ask, questions))
        for q, reply in zip(questions, replies, strict=True):
            got, scheme = seen(reply)
            want = {int(x) for x in q["scheme_numbers"].split(",") if x}
            if q["category"] == "eligibility":
                mark("eligibility: right scheme and verdict from the question alone", q, scheme in want and got == q["expected_result"], (scheme, got))
                facts = reply["state"]["profile"] if reader else read_facts(q["question"])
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
    how = {"model": reader.model, "effort": reader.effort, "usd": round(reader.limits.spent, 4), "fell_back": sorted(fell_back)} if reader else None
    if how:
        print(f'{how["model"]}, effort {how["effort"]}: ${how["usd"]} spent; answered without the model: {how["fell_back"] or "none"}')
    if args.replies:
        args.replies.write_text(json.dumps({"ai": how, "scores": out, "misses": misses, "replies": {q["id"]: r for q, r in zip(questions, replies, strict=True)}},
                                           ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if args.save:
        (ROOT / f"eval/results-chat{'-ai' if reader else ''}.json").write_text(json.dumps({**({"ai": how} if how else {}), "scores": out, "misses": misses}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


asyncio.run(main())
