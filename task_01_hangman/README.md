# Task 1 — Hangman Word Guessing Game (Console)

## Official objective

Develop a terminal-based Hangman game where the user attempts to guess a
hidden word letter by letter within 6 attempts. Implement visual ASCII
gallows art that updates with each incorrect guess, tracks previously
guessed letters, and prevents duplicate penalty deduction.

Suggested approach: select a word with `random.choice()`, track correctly
guessed letters in a set, display a masked string (e.g. `_ A _ H E O N`),
and show the corresponding ASCII stage art for each incorrect guess.

## Required deliverable

Executable console game `hangman.py` with ASCII visual gallows art and
clean victory/defeat screens.

## Official dataset

English word list (10,000-word list) provided via the Datheon dashboard;
a local copy has been downloaded for DATHEON-PY-01 and will be vendored
with the implementation. The game may also fall back to a built-in secret
word array.

## Relevant Python concepts

- Functions and control flow (`if`, loops)
- Strings, lists and sets
- `random.choice()` for word selection
- Terminal input/output, input validation, explicit error handling
- Separating game logic from terminal interaction so logic can be tested

## Implementation status

Not started
