# Task 4 — Rule-Based Interactive Terminal Assistant / Chatbot

## Official objective

Implement a rule-based customer support or product assistant. The bot
parses user input for keywords and regular expressions, handles queries
regarding business hours, product FAQs, and returns contextual responses.
It includes fallback handling for unrecognized queries and clean exit
commands (`bye`, `exit`, `quit`).

## Required deliverable

Interactive conversational chatbot `chatbot.py` with error handling and
multi-intent matching. ✅ Implemented (DATHEON-PY-04).

> This is a **rule-based** program: deterministic regex/keword matching
> over a validated FAQ dataset. It is not a trained model or generative
> AI, and makes no such claim.

## How to run

```bash
python task_04_chatbot/chatbot.py
python task_04_chatbot/chatbot.py --faq path/to/custom_faq.json
```

Try: `hello` · `What are your hours of operation?` ·
`How much does it cost, and how do I submit my project?` (multi-intent) ·
`When will I receive my certificate?` · `thanks, bye!`
(`bye`/`exit`/`quit` end the conversation; Ctrl-C also exits cleanly.)

## Design notes

- **Normalisation first:** lowercase, collapse whitespace, trim trailing
  punctuation — one boundary where messy input becomes canonical.
- **Regex intents with word boundaries** (`\b…\b`), in a fixed priority
  order: goodbye, thanks, business hours, pricing, contact, product,
  support, help, greeting. Boundaries prevent false hits such as "hi"
  inside "this" or "exit" inside "existing" (both covered by tests).
- **Multi-intent replies:** a message like *"Hello! Hours and price?"*
  gets greeting + hours + pricing in **one** reply, in a deterministic
  presentation order (greeting first, then priority order) — no
  contradictory fragments, one turn per user message.
- **FAQ matching:** dataset questions are token-matched (stopwords
  removed); the business-hours answer is taken from the dataset's own
  hours entry when present. Ties resolve to the first entry (stable).
- **Conversation state:** `GREETING → INTENT → RESOLUTION → EXIT`
  stage machine plus turn count / last-intents context. Empty input
  re-prompts without counting as a turn or advancing the stage.
- **Validated dataset:** `load_faq` rejects malformed JSON, wrong
  shapes, empty fields, and duplicate questions with precise errors;
  the CLI exits 1 with a clear message instead of crashing mid-chat.

## Dataset

`sample_faq.json` — the Datheon-provided sample (610 bytes): a
`greetings` list (5 phrases) and 3 FAQ pairs (hours of operation,
project submission, certificate timeline). Validated at load time;
inspect it before extending it. A custom dataset via `--faq` must keep
the same shape.

## Tests

```bash
python -m pytest tests/test_chatbot.py -q   # 40 tests
```

Covered: normalisation, case-insensitivity, word-boundary behaviour,
every intent, exit words, help-me vs help disambiguation, multi-intent
single-reply behaviour, FAQ matching (hours/submission/certificate),
unknown-query fallback, empty input, stage transitions, terminal loops
(scripted + EOF), dataset validation errors (malformed/missing fields/
duplicates/missing file), CLI failure exit code.

## Relevant Python concepts

Regular expressions with boundaries, string normalisation pipelines,
JSON load + schema validation, enums for intents/stages, dataclasses,
deterministic priority resolution, simple state machines, injectable
I/O for terminal-loop testing.

## Known limitations

- Rule-based coverage is only as broad as its patterns; unseen phrasings
  fall back to the help hint (by design — honest uncertainty).
- FAQ matching is token overlap, not semantics; paraphrases with no
  shared content words will miss.
- Single-turn context only (stage + last intents); no memory across runs.

## Implementation status

Complete — verified by automated tests and a scripted live conversation
(greeting, hours, multi-intent pricing+product+submission, certificate,
unknown fallback, combined thanks+goodbye exit).
