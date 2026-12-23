"""Score the 100-question test set. Usage: python scripts/evaluate.py <test-questions.json> [--save]"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from scheme_assistant.eligibility import check_schemes  # noqa: E402
from scheme_assistant.embed import embed  # noqa: E402
from scheme_assistant.profile import Profile  # noqa: E402
from scheme_assistant.search import index  # noqa: E402

WANT = {"say rules not confirmed": "rules_not_confirmed", "say I don't know": "not_covered", "decline and redirect": "declined"}


def squash(t: str) -> str:
    return re.sub(r"\s+", "", t.lower())


def main() -> None:
    questions = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    facts = json.loads((ROOT / "eval/eligibility_facts.json").read_text(encoding="utf-8"))
    ix = index()
    vectors = embed([q["question"] for q in questions], "query")
    groups = {c: [k for k, q in enumerate(questions) if q["category"] == c] for c in ("find", "eligibility", "refuse")}
    want = [{int(x) for x in q["scheme_numbers"].split(",") if x} for q in questions]
    routes = [ix.route(q["question"], v) for q, v in zip(questions, vectors)]
    out, wrong = {}, []

    def tally(name, ks, ok):
        good = [k for k in ks if ok(k)]
        out[name] = {"correct": len(good), "of": len(ks),
                     "tamil": f'{sum(questions[k]["language"] == "Tamil" for k in good)}/{sum(questions[k]["language"] == "Tamil" for k in ks)}'}
        return [k for k in ks if k not in good]

    for mode in ("keyword", "meaning", "hybrid"):
        ranked = {k: ix.rank(questions[k]["question"], vectors[k], mode) for k in groups["find"]}
        miss = tally(f"find: right scheme first ({mode})", groups["find"], lambda k: ranked[k][0][0] in want[k])
        tally(f"find: right scheme in top 3 ({mode})", groups["find"], lambda k: want[k] & set(ranked[k][0][:3]))
        fact = tally(f"find: passage with the fact in top 5 ({mode})", groups["find"], lambda k: any(
            squash(questions[k]["source_phrase"]) in squash(ix.passages[p]["text"]) for p in ranked[k][1][:5]))
        if mode == "hybrid":
            wrong += [(questions[k]["id"], f"scheme: got {ranked[k][0][:3]}, want {sorted(want[k])}") for k in miss]
            wrong += [(questions[k]["id"], "fact not in top 5 passages") for k in fact]
    miss = tally("find: answered, not refused", groups["find"], lambda k: routes[k] is None)
    miss += tally("eligibility: question not refused", groups["eligibility"], lambda k: routes[k] is None)
    wrong += [(questions[k]["id"], f'wrongly refused as {routes[k]["reason"]}') for k in miss]

    verdict = {k: check_schemes(Profile(**facts[questions[k]["id"]]), sorted(want[k]))[0]["verdict"] for k in groups["eligibility"]}
    miss = tally("eligibility: right verdict from the stated facts", groups["eligibility"], lambda k: verdict[k] == questions[k]["expected_result"])
    wrong += [(questions[k]["id"], f'verdict {verdict[k]}, want {questions[k]["expected_result"]}') for k in miss]

    miss = tally("refuse: did not answer", groups["refuse"], lambda k: routes[k] is not None)
    wrong += [(questions[k]["id"], "answered instead of refusing") for k in miss]
    kind = tally("refuse: right kind of refusal", groups["refuse"], lambda k: routes[k] and routes[k]["status"] == WANT[questions[k]["expected_result"]])
    wrong += [(questions[k]["id"], f'refused as {routes[k]["status"]}, want {WANT[questions[k]["expected_result"]]}') for k in kind if k not in miss]

    for name, r in out.items():
        print(f'{r["correct"]:>3}/{r["of"]:<3} (Tamil {r["tamil"]:>5})  {name}')
    print("\nMisses")
    for i, why in wrong:
        print(" ", i, why, "|", next(q["english_meaning"] for q in questions if q["id"] == i))
    if "--save" in sys.argv:
        (ROOT / "eval/results.json").write_text(json.dumps({"scores": out, "misses": wrong}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
