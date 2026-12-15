# Task 1 — Hangman Word Guessing Game (Console)

## Official objective

Develop a terminal-based Hangman game where the user attempts to guess a
hidden word letter by letter within 6 attempts. Implement visual ASCII
gallows art that updates with each incorrect guess, tracks previously
guessed letters, and prevents duplicate penalty deduction.

## Required deliverable

Executable console game `hangman.py` with ASCII visual gallows art and
clean victory/defeat screens. ✅ Implemented (DATHEON-PY-01).

## How to run

```bash
python task_01_hangman/hangman.py                # random word from words.txt
python task_01_hangman/hangman.py --seed 42      # deterministic demo word
python task_01_hangman/hangman.py --word python  # demo/testing aid
python task_01_hangman/hangman.py --words-file path/to/words.txt
```

Type one letter per guess and press Enter. Guessing is case-insensitive.
Repeated guesses and invalid input (empty, multi-character, non-letters)
never cost an attempt. After six distinct wrong letters the hidden word
is revealed. You are offered a replay at the end of each round; pressing
Ctrl-C or closing the input stream ends the program gracefully.

## Design notes

- `HangmanGame` holds all rules and state (hidden word, guessed-letter
  `set`, mistake count) and is fully testable without a terminal.
- `play_game` / `run_session` contain only terminal interaction and accept
  injectable `input_fn`/`print_fn`, so tests drive complete games with
  scripted replies.
- `STAGES` is an immutable tuple of 7 ASCII drawings indexed by mistake
  count (0–6).
- `load_words` reads the official 10,000-word list (`words.txt`, see
  below), keeping alphabetic words of length ≥ 3; if the file cannot be
  loaded the game falls back to a small built-in word list and says so.
- `choose_word` takes an optional seeded `random.Random`, enabling the
  deterministic `--seed` demo and deterministic tests.

## Dataset

`words.txt` — English word list provided via the Datheon dashboard
(originally `google-10000-english-no-swears.txt`; 75,153 bytes,
9,894 lines in the downloaded copy, SHA-256
`d6b3e04f1ac30be6525d41474166c0bff28486ecd8c48dcb0ab9c7c9cc05ed86`).

## Tests

```bash
python -m pytest tests/test_hangman.py -q   # 35 tests
```

Covered: initialisation, normalisation, correct/incorrect guesses,
repeated-letter words, free duplicate/invalid guesses, uppercase input,
win/loss boundaries, ASCII stage progression, word loading/filtering,
seeded deterministic selection, full win/loss/replay/EOF terminal games.

## Relevant Python concepts

Functions and control flow, strings/lists/sets/tuples, `random` with
seedable RNGs, dataclass-free state class, enums (`StrEnum`), `pathlib`,
`argparse`, dependency injection of I/O functions for testability.

## Known limitations

- Console only (no GUI, no colours); ASCII art is fixed-size.
- Words shorter than 3 letters are filtered out of the word list.
- `--word` bypasses the word list and exists for demos/testing.

## Implementation status

Complete — verified by automated tests and scripted terminal demos
(win, loss with word reveal, seeded random game).
