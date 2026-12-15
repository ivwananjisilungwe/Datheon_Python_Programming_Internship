"""Terminal Hangman word guessing game (DATHEON-PY-01).

The game logic (HangmanGame) is deliberately separated from terminal
interaction (play_game / run_session / main) so every rule can be unit
tested without a keyboard. Word selection accepts an injected
``random.Random`` instance, which makes selection deterministic in tests
and demos (``--seed``).

Run it with::

    python task_01_hangman/hangman.py
    python task_01_hangman/hangman.py --seed 42
    python task_01_hangman/hangman.py --word python   # demo/testing aid
"""

from __future__ import annotations

import argparse
import random
import sys
from collections.abc import Callable
from enum import StrEnum
from pathlib import Path

MAX_MISTAKES = 6
MIN_WORD_LENGTH = 3
DEFAULT_WORDS_FILE = Path(__file__).with_name("words.txt")

# Fallback words used only if words.txt cannot be read. The primary word
# source is the Datheon-provided English word list copied to words.txt.
BUILTIN_WORDS: tuple[str, ...] = (
    "python",
    "hangman",
    "computer",
    "keyboard",
    "terminal",
    "program",
    "function",
    "variable",
    "loop",
    "string",
    "integer",
    "boolean",
    "dictionary",
    "algorithm",
    "interface",
    "knowledge",
    "adventure",
    "mountain",
    "river",
    "garden",
    "window",
    "pencil",
    "planet",
    "rainbow",
    "thunder",
    "village",
    "journey",
    "mystery",
    "library",
    "champion",
)

# One ASCII gallows drawing per mistake count, from 0 (empty gallows) to
# MAX_MISTAKES (complete figure). STAGES[mistakes] is what the player sees.
STAGES: tuple[str, ...] = (
    ("  +---+\n  |   |\n      |\n      |\n      |\n========="),
    ("  +---+\n  |   |\n  O   |\n      |\n      |\n========="),
    ("  +---+\n  |   |\n  O   |\n  |   |\n      |\n========="),
    ("  +---+\n  |   |\n  O   |\n /|   |\n      |\n========="),
    ("  +---+\n  |   |\n  O   |\n /|\\  |\n      |\n========="),
    ("  +---+\n  |   |\n  O   |\n /|\\  |\n /    |\n========="),
    ("  +---+\n  |   |\n  O   |\n /|\\  |\n / \\  |\n========="),
)


class GuessResult(StrEnum):
    """Outcome of a single guess; duplicates and invalid input are free."""

    CORRECT = "correct"
    INCORRECT = "incorrect"
    DUPLICATE = "duplicate"
    INVALID = "invalid"


def load_words(path: Path) -> list[str]:
    """Load candidate words from *path*.

    Lines are stripped and lowercased; only purely alphabetic words of at
    least MIN_WORD_LENGTH characters are kept (single-letter entries such
    as "a" would end the game instantly). Order is preserved and
    duplicates removed.

    Raises:
        FileNotFoundError: if *path* does not exist.
        ValueError: if no usable words remain after filtering.
    """
    raw_lines = path.read_text(encoding="utf-8").splitlines()
    words: list[str] = []
    seen: set[str] = set()
    for line in raw_lines:
        word = line.strip().lower()
        if len(word) >= MIN_WORD_LENGTH and word.isalpha() and word not in seen:
            seen.add(word)
            words.append(word)
    if not words:
        raise ValueError(f"no usable words found in {path}")
    return words


def choose_word(words: list[str], rng: random.Random | None = None) -> str:
    """Choose a word from *words* using *rng* (defaults to module random).

    Passing a seeded ``random.Random`` makes the choice deterministic,
    which the test suite and the ``--seed`` demo flag rely on.
    """
    if not words:
        raise ValueError("cannot choose a word from an empty word list")
    picker = rng if rng is not None else random
    return picker.choice(words)


class HangmanGame:
    """State and rules for one round of Hangman.

    Invariants: ``mistakes`` only increases on a *new* incorrect letter;
    ``guessed`` holds every distinct valid letter tried (correct or not).
    """

    def __init__(self, word: str, max_mistakes: int = MAX_MISTAKES) -> None:
        cleaned = word.strip().lower()
        if not cleaned or not cleaned.isalpha():
            raise ValueError(f"hidden word must be non-empty letters only: {word!r}")
        if max_mistakes < 1:
            raise ValueError("max_mistakes must be at least 1")
        self.word = cleaned
        self.max_mistakes = max_mistakes
        self.guessed: set[str] = set()
        self.mistakes = 0

    def guess(self, raw: str) -> GuessResult:
        """Apply one guess and return its outcome.

        Input is normalised (stripped, lowercased). Anything that is not
        exactly one letter is INVALID and anything already tried is
        DUPLICATE; neither costs an attempt.
        """
        letter = raw.strip().lower()
        if len(letter) != 1 or not letter.isalpha():
            return GuessResult.INVALID
        if letter in self.guessed:
            return GuessResult.DUPLICATE
        self.guessed.add(letter)
        if letter in self.word:
            return GuessResult.CORRECT
        self.mistakes += 1
        return GuessResult.INCORRECT

    def masked_word(self, separator: str = " ") -> str:
        """Return the word with unguessed letters shown as underscores."""
        return separator.join(ch if ch in self.guessed else "_" for ch in self.word)

    @property
    def remaining_attempts(self) -> int:
        """Incorrect guesses still available before the round is lost."""
        return self.max_mistakes - self.mistakes

    @property
    def is_won(self) -> bool:
        """True once every distinct letter of the word has been guessed."""
        return set(self.word) <= self.guessed

    @property
    def is_lost(self) -> bool:
        """True once the mistake budget is exhausted."""
        return self.mistakes >= self.max_mistakes

    @property
    def is_over(self) -> bool:
        """True when the round has ended in a win or a loss."""
        return self.is_won or self.is_lost

    @property
    def stage(self) -> str:
        """ASCII gallows art for the current mistake count."""
        return STAGES[min(self.mistakes, len(STAGES) - 1)]


def play_game(
    word: str,
    input_fn: Callable[[str], str] = input,
    print_fn: Callable[[str], None] = print,
) -> bool:
    """Play one terminal round for *word*; return True if the player won.

    ``input_fn``/``print_fn`` are injectable so tests can drive a full
    game deterministically. EOF (piped input exhausted) ends the round
    gracefully as a loss-free abort: the word is not revealed as a defeat.
    """
    game = HangmanGame(word)
    print_fn("Welcome to Hangman!")
    print_fn(f"Guess the hidden word. You have {game.max_mistakes} mistakes allowed.")
    while not game.is_over:
        print_fn("")
        print_fn(game.stage)
        print_fn(f"Word: {game.masked_word()}")
        print_fn(f"Guessed letters: {' '.join(sorted(game.guessed)) or '(none)'}")
        print_fn(f"Mistakes remaining: {game.remaining_attempts}")
        try:
            raw = input_fn("Guess a letter: ")
        except EOFError:
            print_fn("\nInput ended — thanks for playing!")
            return False
        result = game.guess(raw)
        if result is GuessResult.INVALID:
            print_fn("Please enter exactly one letter.")
        elif result is GuessResult.DUPLICATE:
            print_fn("You already guessed that letter — no penalty.")
        elif result is GuessResult.INCORRECT:
            print_fn("Wrong guess!")
    print_fn("")
    print_fn(game.stage)
    if game.is_won:
        print_fn(f"Congratulations, you guessed the word: {game.word}")
        return True
    print_fn(f"Out of guesses! The hidden word was: {game.word}")
    return False


def run_session(
    word_provider: Callable[[], str],
    input_fn: Callable[[str], str] = input,
    print_fn: Callable[[str], None] = print,
) -> None:
    """Play rounds repeatedly, offering a replay after each one."""
    while True:
        play_game(word_provider(), input_fn=input_fn, print_fn=print_fn)
        try:
            answer = input_fn("Play again? [y/n]: ")
        except EOFError:
            print_fn("\nThanks for playing!")
            return
        if answer.strip().lower() not in {"y", "yes"}:
            print_fn("Thanks for playing!")
            return


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point. Returns a process exit code."""
    parser = argparse.ArgumentParser(description="Terminal Hangman game.")
    parser.add_argument(
        "--word",
        help="use this hidden word (demo/testing aid; normally omitted)",
    )
    parser.add_argument(
        "--words-file",
        type=Path,
        default=DEFAULT_WORDS_FILE,
        help=(
            f"word list to load (default: {DEFAULT_WORDS_FILE.name} beside this script)"
        ),
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="seed random word selection for a deterministic demo game",
    )
    args = parser.parse_args(argv)

    rng = random.Random(args.seed) if args.seed is not None else None

    def provider() -> str:
        if args.word:
            return args.word
        try:
            words = load_words(args.words_file)
        except (OSError, ValueError) as exc:
            print(
                f"Could not load words from {args.words_file} ({exc}); "
                "using built-in word list.",
                file=sys.stderr,
            )
            words = list(BUILTIN_WORDS)
        return choose_word(words, rng)

    try:
        run_session(provider)
    except KeyboardInterrupt:
        print("\nInterrupted — thanks for playing!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# --- Vercel serverless handler (demo) ---
import json as _json
from http.server import BaseHTTPRequestHandler as _BaseRequestHandler


class handler(_BaseRequestHandler):
    def _send(self, payload, status=200):
        body = _json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        return _json.loads(raw.decode() or "{}")

    def do_GET(self):
        self._send({"ok": True, "service": "hangman", "max_mistakes": MAX_MISTAKES})

    def do_POST(self):
        try:
            data = self._read()
            word = str(data.get("word", "")).strip().lower()
            game = HangmanGame(word)
            for letter in data.get("guessed", []):
                game.guess(str(letter))
            result = game.guess(str(data.get("letter", "")))
            self._send(
                {
                    "result": str(result),
                    "masked": game.masked_word(),
                    "guessed": sorted(game.guessed),
                    "mistakes": game.mistakes,
                    "remaining": game.remaining_attempts,
                    "stage": game.stage,
                    "is_won": game.is_won,
                    "is_lost": game.is_lost,
                    "word": game.word if game.is_over else None,
                }
            )
        except Exception as exc:  # demo endpoint: surface message as JSON
            self._send({"error": str(exc)}, status=400)

    def log_message(self, *args):
        pass
