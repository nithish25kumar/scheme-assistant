# Scheme assistant

An MCP server that helps people find government schemes in Tamil or English. It covers 27 schemes: 15 central and 12 from Tamil Nadu.
Answers come from saved official documents, and fixed rules in code decide eligibility.

## Tools

| Tool | What it does |
| --- | --- |
| `search_schemes` | Finds passages in the official documents, each with its link and date checked. Refuses when it should not answer. |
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

- **Works with or without an AI model.** Without one, fixed patterns read facts from a sentence (`facts.py`), and running it costs nothing in API fees. The next section describes the model.
- **Facts are shown back.** The person can remove anything that was misread. Doubtful facts are left out and asked about instead.
- **When the exact detail is missing, it says so.** Related passages are labelled as possibly not holding the answer.
- **Nothing is stored here.** Answers stay in the browser tab and travel with each request. Messages are not logged. With the AI model on, typed messages go to that service, and the page says so.
- **Not covered:** Tamil typed in English letters ("enakku 65 vayasu"). Questions outside the fixed kinds get quoted passages, usually in English.

`python scripts/evaluate_chat.py <test-questions.json>` sends each question through the whole conversation. `eval/results-chat-first-run.json` has the first run and `eval/results-chat.json` the latest. The fact patterns were written after seeing the 100 questions, so neither is an unseen score.

### The AI model

Set `ANTHROPIC_API_KEY` in the environment to turn it on. Claude Haiku 5.5 then does two jobs in `ai.py`, and code checks both:

| Job | Check |
| --- | --- |
| Sort the message, pick the scheme and read the facts | Each fact must come with words that are in the message. The rules in `rules.py` still decide eligibility. |
| Find the answer in the official passages | The quote must be in the passage word for word, and every number in the answer must be in the quote. Otherwise the page says "I don't know" or shows only the quote. |

- **Declined questions** get the fixed wording in `data/intents.json`, never the model's.
- **If the service fails** or a limit is reached, the page works as it does without a model.
- **Only typed text is sent**, with the question it answers and the name of the scheme being checked. Button presses and short answers are not sent, and a message with a long number never is.
- **Limits:** $0.50 a day (`SCHEME_AI_DAILY_USD`) and 40 messages an hour from one address (`SCHEME_AI_PER_HOUR`). They restart with the server, so also set a spending limit on the API account.
- `SCHEME_AI_MODEL` and `SCHEME_AI_EFFORT` change the model and how much it thinks.

`python scripts/evaluate_chat.py <questions.json> --ai --replies replies.json` scores the page with the model. It lists any question that was answered without it.

To put it online, `Dockerfile` and `render.yaml` are ready for Render. It uses about 310 MB of memory while running, or 370 MB with the AI model on.

## How it works

- **Search:** BM25 keywords and multilingual-e5-small embeddings, joined by reciprocal rank. Scheme names in both languages are attached to each passage, so a Tamil question can find an English document.
- **Refusals:** other states, long numbers and schemes on hold are caught by plain rules. Otherwise the question is compared with example questions the app should and should not answer (`data/intents.json`).
- **Eligibility:** each condition is met, not met or unknown (`rules.py`). An unknown fact never counts as a failure. A test checks that every cited phrase is in the saved document.

## Accuracy

`python scripts/evaluate.py <test-questions.json>` scores the 100 questions. `eval/results.json` has the latest scores and `eval/results-first-run.json` has the first run, before any fixes.

Read the scores with these limits in mind:

- After the first run, the example questions were extended and the ranking was tuned on `eval/dev_questions.json`, a separate set. The misses in the first run guided what to extend, so later scores are not from an unseen test.
- Eligibility verdicts are scored from facts typed by hand in `eval/eligibility_facts.json`. Reading those facts out of a sentence is the chat app's job and has not been measured.
- The refusal check stops wrong searches. The final wording of an answer has not been measured either.

## Update the documents

Put new files and `sources.csv` in a folder, change `scripts/make_schemes.py` or `rules.py` if a rule changed, then run:

```bash
uv run python scripts/make_schemes.py
uv run python scripts/build_index.py <folder>   # needs poppler-utils
uv run pytest
```
