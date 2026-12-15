# Task 4 — Rule-Based Interactive Terminal Assistant / Chatbot

## Official objective

Implement a rule-based customer support or product assistant. The bot
parses user input for keywords and regular expressions, handles queries
regarding business hours, product FAQs, and returns contextual responses.
It includes fallback handling for unrecognized queries and clean exit
commands (`bye`, `exit`, `quit`).

Suggested approach: intent-response dictionaries or a JSON dataset,
input normalisation (lowercase, strip whitespace, regex keyword
extraction), conversational state management (greeting → intent
identification → resolution → exit), and graceful fallbacks when query
confidence is low.

## Required deliverable

Interactive conversational chatbot `chatbot.py` with error handling and
multi-intent matching.

## Official dataset

Sample FAQ dataset (JSON: greetings list + FAQ question/answer pairs)
provided via the Datheon dashboard; a local copy has been downloaded for
DATHEON-PY-04.

## Relevant Python concepts

- Functions and string normalisation
- Regular expressions (`re`) and keyword/intent matching
- JSON loading (`json`)
- Loops for conversational turn-taking and clean exit handling
- Separating intent/response logic from terminal input/output
- Automated tests for rule behaviour and fallbacks

## Implementation status

Not started
