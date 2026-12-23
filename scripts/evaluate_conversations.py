"""Score whole conversations. Usage: python scripts/evaluate_conversations.py <conversations.json> [--log FILE]

Each person types a first message and then answers what the app asks, until it shows a result.
evaluate_chat.py looks only at the first reply.
"""
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from mcp import Client  # noqa: E402

from scheme_assistant.chat import Conversation, Turn  # noqa: E402
from scheme_assistant.server import mcp  # noqa: E402

MOST_REPLIES = 20
DONT_KNOW = {"Tamil": "தெரியாது", "English": "I don't know"}


def ending(reply: dict, want: set[int]) -> tuple[str, int | None] | None:
    """(result, scheme) if the conversation is over, else None."""
    for b in reply["blocks"]:
        if b["type"] == "refusal":
            return "refused", None
        if b["type"] == "situations":
            return "situations", None
        if b["type"] == "results":
            for key, name in (("eligible", "eligible"), ("more", "needs more info"), ("no", "not eligible")):
                if hit := [c["id"] for c in b[key]]:
                    return name, next((i for i in hit if i in want), hit[0])
        if b["type"] == "about" and b["scheme"]["id"] not in want:
            return "about", b["scheme"]["id"]
    return None


def next_turn(reply: dict, person: dict) -> Turn:
    """What the person does next."""
    state, unknown = reply["state"], DONT_KNOW[person["language"]]
    for b in reply["blocks"]:
        if b["type"] == "question":
            return Turn(action="message", text=person["answers"].get(b["field"], unknown), state=state)
        if b["type"] == "family":
            boxes = [o["key"] for o in b["options"]]
            ticked = [k for k in boxes if person["facts"].get(k)]
            known = all(k in person["facts"] for k in boxes)
            return Turn(action="family", choices=ticked if ticked or known else ["unknown"], state=state)
        if b["type"] == "about":
            return Turn(action="check", scheme_id=b["scheme"]["id"], state=state)
    raise ValueError(f"nothing to do next for {person['id']}: {[b['type'] for b in reply['blocks']]}")


async def talk(call, person: dict) -> dict:
    want = {int(x) for x in str(person["scheme_numbers"]).split(",")}
    turn, log, pressed, no_reply = Turn(action="message", text=person["question"]), [], False, []
    for _ in range(MOST_REPLIES):
        reply = await Conversation(call, turn.state).run(turn)
        log.append({"person": turn.model_dump(exclude={"state"}, exclude_defaults=True), "app": reply["blocks"], "facts": reply["state"]["profile"]})
        if end := ending(reply, want):
            break
        no_reply += [b["field"] for b in reply["blocks"] if b["type"] == "question" and b["field"] not in person["answers"]]
        no_reply += [o["key"] for b in reply["blocks"] if b["type"] == "family" for o in b["options"] if o["key"] not in {**person["facts"], **person["answers"]}]
        turn = next_turn(reply, person)
        pressed |= turn.action == "check"
    else:
        end = ("no result", None)
    result, scheme = end
    return {"id": person["id"], "language": person["language"], "expected": person["expected_final"], "result": result, "scheme": scheme,
            "right": result == person["expected_final"] and scheme in want,
            "wrong_verdict": scheme in want and result in ("eligible", "not eligible") and result != person["expected_final"],
            "pressed_check": pressed, "not_in_file": sorted(set(no_reply)), "asked": len(log) - 1 - pressed, "log": log}


async def main() -> None:
    people = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    async with Client(mcp) as client:
        async def call(tool, args):
            r = await client.call_tool(tool, args)
            return r.structured_content or json.loads(r.content[0].text)

        done = [await talk(call, p) for p in people]
    if "--log" in sys.argv:
        Path(sys.argv[sys.argv.index("--log") + 1]).write_text(json.dumps(done, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for name, rows in (("all", done), *((x, [d for d in done if d["language"] == x]) for x in ("English", "Tamil"))):
        if rows:
            print(f'{name}: right {sum(d["right"] for d in rows)}/{len(rows)}, wrong yes or no {sum(d["wrong_verdict"] for d in rows)}, '
                  f'pressed the check button {sum(d["pressed_check"] for d in rows)}, questions asked on average {sum(d["asked"] for d in rows) / len(rows):.1f}')
    for d in done:
        if not d["right"]:
            print("  ", d["id"], "expected", d["expected"], "| got", d["result"], d["scheme"], "WRONG VERDICT" if d["wrong_verdict"] else "", f'asked but not in the file: {d["not_in_file"]}' if d["not_in_file"] else "")


asyncio.run(main())
