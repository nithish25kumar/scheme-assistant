# Scheme assistant

An MCP server that helps people find government schemes in Tamil or English. It covers 27 schemes: 15 central and 12 from Tamil Nadu.
Answers come from saved official documents, and fixed rules in code decide eligibility.

## Tools

| Tool | What it does |
| --- | --- |
| `search_schemes` | Finds a short answer and passages in the official documents, each with its link and date checked. Refuses when it should not answer. |
| `get_scheme_details` | Benefit, documents needed, how to apply and sources for one scheme. |
| `check_eligibility` | `eligible`, `not eligible` or `needs more info`, with the rule and the words in the document behind it. |
| `list_missing_details` | The next questions to ask, in both languages, most useful first. |

## Run it

```bash
uv sync
uv run scheme-assistant          # stdio, for Claude and other MCP apps
uv run scheme-assistant --http   # streamable HTTP
```

The first search downloads a 120 MB model from Hugging Face. No API key is needed. If the download fails behind a proxy, set `HF_HUB_DISABLE_XET=1`.

## Chat page

```bash
uv run scheme-assistant-web      # http://127.0.0.1:8000
```

Someone asks in Tamil or English, answers short questions and gets each verdict with the rule and the official source. The page is an MCP client of the four tools above.

- **No AI model writes the answers.** Fixed patterns read facts from a sentence (`facts.py`), and every line shown is either written in `wording.py` or quoted from a saved document. Running it costs nothing in API fees.
- **Facts are shown back.** The person can remove anything that was misread. Doubtful facts are left out and asked about instead.
- **When the exact detail is missing, it says so.** Related passages are labelled as possibly not holding the answer.
- **Nothing is stored.** Answers stay in the browser tab and travel with each request. Messages are not logged.
- **Replies:** `replies.py` reads the answer to the question just asked, such as "illa", "3 weeks" or "என் பேர்ல தான்". After two replies it can't read, the app moves on and treats the fact as unknown.
- **Spoken Tamil:** `spoken.py` turns spoken Tamil ("வயசு", "புருஷன்") and common Tamil typed in English letters ("enakku 65 vayasu") into written Tamil before anything else reads it. Rare spellings are still missed.
- **Voice:** people can speak and listen in Tamil and English, with the speech features their browser already has (`static/voice.js`), so it costs nothing and needs no key. See [Voice](#voice).
- **Not covered:** Questions outside the fixed kinds get quoted passages, usually in English.

- **Short answers come first.** `data/answers.json` holds 239 one or two sentence answers in both languages. Each carries the exact words of the document it rests on, and a test checks those words are there.

### Voice

- **Speaking:** the microphone button turns speech into text and sends it. The words are shown, and wrong facts can be removed as usual. `voice.py` reads what speech leaves out: it adds the missing question mark, and lets someone say "farmer", "none" or "show results" instead of tapping.
- **Listening:** every reply has a Listen button that reads all of it. After someone speaks once, the app also reads the heading or question of each new reply by itself, until they tap Stop. Quotes and links stay on the screen.
- **Tamil voice:** many devices have no working Tamil voice, so all 1,019 Tamil sentences the app can say are recorded in advance (`static/tamil/`, 17 MB). This works because every reply is fixed text. `scripts/say_tamil.py` turns numbers, dates and short forms into Tamil words first. English uses the voice of the browser.
- **Privacy:** the server never gets any sound. Many browsers send speech to their maker, such as Google or Apple, so the page says so and asks first. It uses speech recognition on the device when the browser offers it for that language, and prefers voices on the device.
- **Limits:** the microphone button is hidden in browsers without speech recognition, such as Firefox. The recorded voice is computer-made and was checked by speech recognition, not yet by a Tamil listener. How well a browser hears Tamil has not been measured.

After changing any Tamil text, run `scripts/record_tamil.py`; a test fails until you do. The voice is [Piper's Google Tamil voice](https://huggingface.co/rhasspy/piper-voices), and the recordings are shared under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

`node --test tests/voice.test.mjs` tests the browser part with a fake microphone and voice.

`python scripts/evaluate_chat.py <test-questions.json>` sends each question through the whole conversation. `eval/results-chat-first-run.json` has the first run and `eval/results-chat.json` the latest. The fact patterns were written after seeing the 100 questions, so neither is an unseen score.

To put it online, `Dockerfile` and `render.yaml` are ready for Render. It uses about 310 MB of memory while running.

`netlify.toml` puts the page on Netlify too. Netlify serves the page and the Tamil recordings, and passes each chat request on to the Render server, because it can't run the Python app. Render's free server sleeps after 15 quiet minutes, so the page keeps asking while it wakes up, for up to about two minutes. A copy of this project needs its own server address in `netlify.toml`.

## How it works

- **Search:** BM25 keywords and multilingual-e5-small embeddings, joined by reciprocal rank. Scheme names in both languages are attached to each passage, so a Tamil question can find an English document.
- **Short answers:** the question, without the scheme's name, is compared with example questions written for each answer. A weak match is shown as the closest thing found, not as the answer.
- **Sorting:** narrow patterns (`sorting.py`) catch requests to hide facts, check an application or fill in a form, and spot yes or no questions about the person, which go to the eligibility rules.
- **Refusals:** other states, long numbers and schemes on hold are caught by plain rules. Otherwise the question is compared with example questions the app should and should not answer (`data/intents.json`).
- **Facts:** `facts.py` reads each clause and `details.py` reads what needs the whole message, such as how land was acquired or a wedding date. Numbers in words work in both languages (`numbers.py`).
- **Eligibility:** each condition is met, not met or unknown (`rules.py`). An unknown fact never counts as a failure. A test checks that every cited phrase is in the saved document.

## Accuracy

`python scripts/evaluate.py <test-questions.json>` scores the 100 questions. `eval/results.json` has the latest scores and `eval/results-first-run.json` has the first run, before any fixes.

`eval/chat_dev.json` has 384 questions written while improving the patterns. Every miss in it was used to fix something, so it guards against regressions and is not an accuracy score.

### Unseen questions

Each set has 100 new questions (50 English, 50 Tamil), sent once to a frozen version as a single typed message. Later sets use more spoken Tamil, so the rows are not directly comparable.

| Version | Information questions: right scheme | ...and the reply holds the fact | Eligibility: right result from the first message | Should refuse: did not answer |
|---|---|---|---|---|
| 8fd3fe7 | 31/36 | 18/36 | 21/41 | 20/23 |
| 7e9c047 | 30/35 | 20/35 | 11/40 | 21/25 |
| 501236c | 32/35 | 25/35 | 16/40 | 20/25 |

In the last run the app gave a yes or no on 12 of the 40 eligibility questions, and all 12 were right. Most of the others got a follow-up question instead. One expected answer in that set was corrected after scoring, against the state social welfare charter; with the correction the score is 17/40. The questions and expected answers have not been independently reviewed.

`python scripts/evaluate_conversations.py <conversations.json>` scores whole conversations: a person types a first message and then answers what the app asks. `eval/conversations_dev.json` has 62 practice people and `eval/replies_dev.json` has 340 short replies; both were used for fixes.

| Version | Whole conversations: right scheme and right final result | English | Tamil | Yes or no answers that were right | Questions asked on average |
|---|---|---|---|---|---|
| 7b3cf2f | 50/60 | 25/30 | 25/30 | 46/50 | 2.6 |

These are 60 new people (29 eligible, 26 not eligible, 5 undecidable), run once on a frozen version with scoring rules set beforehand. This is a different and easier test than the first message alone, because the app gets to ask for what is missing. In 12 of the 60 the person first had to press the "check if I can get it" button. One of the 50 was right for a wrong reason: the app read a widow as a man. The set's description, read before the version was frozen, named three facts the app then gained rules for. The misses, including the four wrong yes or no answers, have since been fixed, so the set can't be used for a new score. The people and the expected results have not been independently reviewed.

Read the scores with these limits in mind:

- After the first run, the example questions were extended and the ranking was tuned on `eval/dev_questions.json`, a separate set. The misses in the first run guided what to extend, so later scores are not from an unseen test.
- Eligibility verdicts are scored from facts typed by hand in `eval/eligibility_facts.json`. The unseen table above includes reading those facts from a sentence.
- The refusal check stops wrong searches. Whether a reply holds the expected fact was judged by reading it.

## Update the documents

Put new files and `sources.csv` in a folder, change `scripts/make_schemes.py` or `rules.py` if a rule changed, then run:

```bash
uv run python scripts/make_schemes.py
uv run python scripts/build_index.py <folder>   # needs poppler-utils
uv run pytest
```
