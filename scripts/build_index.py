"""Turn the saved official documents into searchable passages with embeddings.

Usage: python scripts/build_index.py <folder with originals/ and sources.csv>
Needs pdftotext (poppler-utils). Writes passages.json, sources.json and index.npz
in scheme_assistant/data.
"""
import csv
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

import numpy as np

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from scheme_assistant.embed import embed  # noqa: E402

DATA = ROOT / "scheme_assistant/data"
WORDS, OVERLAP = 110, 30

# The two charters and the health note cover many other schemes, so only these pages are used.
# (first page, last page, start marker, end marker, scheme ids)
SECTIONS = {
    "03-04-tn-agriculture-charter-2026-27.pdf": [
        (50, 50, None, None, [3]), (53, 55, "XV) Income Support", None, [1]), (58, 58, None, None, [4])],
    "22-25-tn-social-welfare-charter-2025-26.pdf": [
        (6, 7, None, "2.1.2 Tamizh", [22]), (7, 8, "2.1.2 Tamizh", "2.1.3", [23]), (34, 37, "2.2.1 Chief", None, [25])],
    # The pension tables come from the typed extract, which was compared with this PDF on 2026-12-23.
    "16-21-tn-pensions-policy-2026-27.pdf": [
        (33, 34, "2.11.6 Online Data", None, [16, 17, 18, 19, 20]), (51, 54, "2.18.1 Eligibility", None, [21])],
    "26-tn-health-policy-2026-27.pdf": [(333, 335, "6.6.1.", None, [26])],
    "12-health-for-all-pib-2025.pdf": [(1, 99, "In a landmark expansion", "Not just this", [12])],
    "14-15-insurance-pib-2026.pdf": [
        (1, 99, "Life Insurance - Pradhan", "Accidental Insurance - Pradhan", [14]),
        (1, 99, "Accidental Insurance - Pradhan", "Health Insurance - Ayushman", [15])],
}
# Extracts that cover several schemes: split at these headings instead.
PENSIONS = "16-21-tn-pensions-policy-2026-27-extract.txt"
HOSPITAL = "26-mrmbs-erode.html"
# One line per scheme: the text a line starts with, and its scheme.
LISTS = {
    "16-21-tn-esevai-document-list.txt": {"Indira Gandhi National Old Age": 16, "Destitute Widow": 17, "Destitute Deserted": 18, "Unmarried Women": 19,
                                          "Differently Abled": 20, "Chief Minister Uzhavar": 21, "Small / Marginal": 4},
    "16-21-chennai-pension-documents.txt": {"Old age": 16, "Widow pension": 17, "Destitute widow": 17, "Destitute deserted": 18, "Unmarried": 19,
                                            "Disability pension": 20, "Differently abled": 20, "CMUPT": 21},
}
# Older documents that a newer source has overtaken on one point: (scheme, pattern, warning).
OVERTAKEN = [(25, r"40 years", "The sterilisation age here is out of date. District pages from October and November 2026 say before 49 years.")]


class _Text(HTMLParser):
    SKIP = {"script", "style", "nav", "footer", "header", "noscript"}

    def __init__(self):
        super().__init__()
        self.out, self.depth = [], 0

    def handle_starttag(self, tag, attrs):
        self.depth += tag in self.SKIP
        if tag in {"p", "br", "li", "tr", "div", "td", "th", "h1", "h2", "h3", "h4", "h5"}:
            self.out.append("\n")

    def handle_endtag(self, tag):
        self.depth -= tag in self.SKIP and self.depth > 0

    def handle_data(self, data):
        if not self.depth:
            self.out.append(data)


def pdf_text(path: Path, first=1, last=999) -> str:
    return subprocess.run(["pdftotext", "-f", str(first), "-l", str(last), str(path), "-"],
                          capture_output=True, text=True, check=True).stdout


def between(text: str, start: str | None, end: str | None) -> str:
    flat = re.sub(r"\s+", " ", text)
    a = flat.index(start) if start else 0
    b = flat.index(end, a + 1) if end else len(flat)
    return flat[a:b]


def clean(text: str) -> str:
    text = text.replace("\ufffd", " ").replace("\x0c", " ")
    text = text.replace("ﬁ", "fi").replace("ﬀ", "ff").replace("ﬂ", "fl").replace("ﬃ", "ffi")
    return re.sub(r"\s+", " ", text).strip()


def repair_kmy(text: str) -> str:
    """The 2026 PM-KMY PDF maps its "ti", "ft" and "tt" ligatures to stray characters."""
    text = re.sub(r"(?<=[a-z])[U)](?=[a-z])", "ti", text)
    text = re.sub(r"(?<=\ba)[\\\[](?=er\b)", "ft", text)
    return text.replace("aPain", "attain").replace("submided", "submitted").replace("adached", "attached")


def chunks(text: str) -> list[str]:
    words, out, i = text.split(), [], 0
    while i < len(words):
        out.append(" ".join(words[i:i + WORDS]))
        if i + WORDS >= len(words):
            break
        i += WORDS - OVERLAP
    return out


def sections(path: Path, ids: list[int]):
    """Yields (scheme ids, first page or None, text)."""
    name = path.name
    if name in SECTIONS:
        for first, last, start, end, sids in SECTIONS[name]:
            yield sids, first if last < 99 or first > 1 else None, between(pdf_text(path, first, last), start, end)
    elif name == PENSIONS:
        t = path.read_text(encoding="utf-8")
        body = t[t.index("Table 2.2"):]
        t22, rest = body.split("Table 2.3", 1)
        t23, rest = rest.split("Table 2.4", 1)
        t24, t28 = rest.split("Table 2.8", 1)
        line = lambda block, n: next(l for l in block.splitlines() if l.startswith(f"{n}. "))  # noqa: E731
        amounts = "Table 2.4" + t24
        free_house = t23[t23.index("The value of fixed assets"):]
        rows = {16: [line(t22, 3), line(t23, 1)], 17: [line(t22, 2), line(t23, 2)], 18: [line(t22, 4)],
                19: [line(t22, 5)], 20: [line(t22, 1), line(t23, 3)]}
        for sid, lines in rows.items():
            yield [sid], 27, " ".join(lines) + " " + free_house
        yield [16, 17, 18, 19, 20], 30, amounts
        yield [21], 52, "Table 2.8" + t28
    elif name in LISTS:
        for line in path.read_text(encoding="utf-8").splitlines():
            for start, sid in LISTS[name].items():
                if line.startswith(start):
                    yield [sid], None, "Documents needed. " + line
    elif path.suffix == ".pdf":
        t = pdf_text(path)
        yield ids, None, repair_kmy(t) if name == "02-pm-kmy-pib-2026.pdf" else t
    elif path.suffix == ".html":
        p = _Text()
        p.feed(path.read_text(encoding="utf-8", errors="replace"))
        t = "".join(p.out)
        yield ids, None, between(t, "3.1.1 Dr.Muthulakshmi", "3.1.2 Mother") if name == HOSPITAL else t
    else:
        t = path.read_text(encoding="utf-8")
        yield ids, None, t[t.index("]") + 1:]  # drop the note about how the copy was made


def templated(templates: dict[str, list[str]], schemes: dict[int, dict]):
    """The same scheme names appear in questions to answer and questions to refuse, so the
    comparison in search.py turns on what is being asked rather than which scheme is named."""
    who = ["farmer", "widow", "student", "labourer", "pregnant woman", "tailor"]
    who_ta = ["விவசாயி", "விதவை", "மாணவர்", "கூலித் தொழிலாளி", "கர்ப்பிணி", "தையல்காரர்"]
    short = lambda name: name.split("(")[0].strip()  # noqa: E731
    for label, lines in templates.items():
        for j, (i, s) in enumerate(schemes.items()):
            for m, line in enumerate(lines):
                yield (str(i) if label == "scheme" else label), line.format(
                    en=short(s["name_en"]), ta=short(s["name_ta"]), n=18 + (j * 13 + m * 7) % 60, who=who[(j + m) % 6], who_ta=who_ta[(j + m) % 6])


def main(folder: Path) -> None:
    schemes = {s["id"]: s for s in json.loads((DATA / "schemes.json").read_text(encoding="utf-8"))["schemes"]}
    passages, sources = [], {}
    with open(folder / "sources.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            ids = [int(x) for x in row["scheme_numbers"].split(",")]
            sources[row["file"]] = {"schemes": ids, "url": row["source_url"], "date_checked": row["date_checked"]}
            for sids, page, text in sections(folder / "originals" / row["file"], ids):
                for part in chunks(clean(text)):
                    warning = next((w for s, pat, w in OVERTAKEN if [s] == sids and re.search(pat, part)), None)
                    passages.append({"schemes": sids, "file": row["file"], "page": page, "url": row["source_url"],
                                     "date_checked": row["date_checked"], "text": part, **({"warning": warning} if warning else {})})
    # The scheme's names go in front, so a Tamil question can match an English document.
    texts = [" / ".join(f'{schemes[i]["name_en"]} {schemes[i]["name_ta"]}' for i in p["schemes"][:2]) + ". " + p["text"] for p in passages]
    cards = [f'{s["name_en"]} {s["name_ta"]}. {s["benefit_en"]} {s["benefit_ta"]} {" ".join(s["aliases"])}' for s in schemes.values()]
    intents = json.loads((DATA / "intents.json").read_text(encoding="utf-8"))
    answers = json.loads((DATA / "answers.json").read_text(encoding="utf-8"))
    asks = [(k, q) for k, a in enumerate(answers) for q in a["asks"]]
    written = sum(map(len, intents["scheme_questions"].values()))  # these also help rank schemes
    examples = [(k, e) for k, v in intents["scheme_questions"].items() for e in v] + \
               [(g["id"], e) for g in intents["refusals"] for e in g["examples"]] + \
               list(templated(intents["templates"], schemes))
    (DATA / "passages.json").write_text(json.dumps(passages, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (DATA / "sources.json").write_text(json.dumps(sources, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    np.savez_compressed(DATA / "index.npz", passages=embed(texts, "passage"), cards=embed(cards, "passage"),
                        examples=embed([e for _, e in examples], "query"), example_labels=np.array([k for k, _ in examples]), written=written,
                        asks=embed([q for _, q in asks], "query"), ask_answers=np.array([k for k, _ in asks]))
    print(f"{len(passages)} passages, {len(cards)} scheme cards, {len(examples)} example questions, {len(answers)} answers")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
