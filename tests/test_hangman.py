"""Tests for DATHEON-PY-01 (task_01_hangman/hangman.py).

Game logic is tested directly; terminal interaction is tested by driving
play_game/run_session with scripted input functions — no monkeypatched
builtins needed.
"""

import importlib.util
import random
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[1]
_MODULE_PATH = _REPO_ROOT / "task_01_hangman" / "hangman.py"
_spec = importlib.util.spec_from_file_location("hangman", _MODULE_PATH)
assert _spec is not None and _spec.loader is not None
hangman = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hangman)

GuessResult = hangman.GuessResult


def scripted(inputs):
    """Build (input_fn, printed_lines) from a list of reply strings."""
    replies = iter(inputs)
    printed: list[str] = []

    def fake_input(prompt: str = "") -> str:
        return next(replies)

    return fake_input, printed, printed.append


# --- Game initialisation -------------------------------------------------


def test_initial_state():
    game = hangman.HangmanGame("python")
    assert game.masked_word() == "_ _ _ _ _ _"
    assert game.mistakes == 0
    assert game.remaining_attempts == 6
    assert game.guessed == set()
    assert not game.is_won and not game.is_lost and not game.is_over


def test_hidden_word_is_normalised_to_lowercase():
    game = hangman.HangmanGame("PyThOn")
    assert game.word == "python"


@pytest.mark.parametrize("bad_word", ["", "   ", "abc1", "hi there", "w0rd"])
def test_invalid_hidden_word_rejected(bad_word):
    with pytest.raises(ValueError):
        hangman.HangmanGame(bad_word)


# --- Guessing rules --------------------------------------------------------


def test_correct_guess_reveals_all_occurrences():
    game = hangman.HangmanGame("banana")
    assert game.guess("a") is GuessResult.CORRECT
    assert game.masked_word() == "_ a _ a _ a"
    assert game.mistakes == 0


def test_incorrect_guess_costs_one_attempt():
    game = hangman.HangmanGame("python")
    assert game.guess("z") is GuessResult.INCORRECT
    assert game.mistakes == 1
    assert game.remaining_attempts == 5


def test_uppercase_guess_is_case_insensitive():
    game = hangman.HangmanGame("python")
    assert game.guess("P") is GuessResult.CORRECT
    assert "p" in game.guessed


def test_repeated_correct_guess_is_free():
    game = hangman.HangmanGame("python")
    game.guess("p")
    assert game.guess("p") is GuessResult.DUPLICATE
    assert game.mistakes == 0


def test_repeated_incorrect_guess_is_free():
    game = hangman.HangmanGame("python")
    game.guess("z")
    assert game.guess("z") is GuessResult.DUPLICATE
    assert game.mistakes == 1  # duplicate must not deduct again


@pytest.mark.parametrize("bad_input", ["", "   ", "ab", "1", "!", "py"])
def test_invalid_input_is_free_and_untracked(bad_input):
    game = hangman.HangmanGame("python")
    assert game.guess(bad_input) is GuessResult.INVALID
    assert game.mistakes == 0
    assert game.guessed == set()


def test_guess_with_surrounding_whitespace():
    game = hangman.HangmanGame("python")
    assert game.guess("  y  ") is GuessResult.CORRECT


# --- Win / loss ------------------------------------------------------------


def test_win_with_repeated_letters_in_word():
    game = hangman.HangmanGame("banana")
    for letter in "ban":
        game.guess(letter)
    assert game.is_won and game.is_over and not game.is_lost
    assert game.masked_word() == "b a n a n a"


def test_loss_after_six_distinct_wrong_guesses():
    game = hangman.HangmanGame("python")
    for letter in "abcdef":
        game.guess(letter)
    assert game.mistakes == 6
    assert game.is_lost and game.is_over and not game.is_won
    assert game.remaining_attempts == 0
    assert game.word == "python"  # available to reveal after losing


def test_win_on_the_last_allowed_guess():
    game = hangman.HangmanGame("ab", max_mistakes=2)
    game.guess("z")  # one mistake used
    game.guess("a")
    assert not game.is_over
    game.guess("b")
    assert game.is_won


# --- ASCII stages ----------------------------------------------------------


def test_stage_progression_tracks_mistakes():
    game = hangman.HangmanGame("python")
    stages_seen = [game.stage]
    for letter in "qxzjv":  # five wrong letters, none in "python"... 'j' not in word
        game.guess(letter)
        stages_seen.append(game.stage)
    assert len(stages_seen) == 6
    assert len(set(stages_seen)) == 6  # every stage looks different
    assert hangman.STAGES[0] == stages_seen[0]
    assert hangman.STAGES[5] == stages_seen[5]


def test_stage_table_has_one_entry_per_mistake_count():
    assert len(hangman.STAGES) == hangman.MAX_MISTAKES + 1


# --- Word loading / selection ----------------------------------------------


def test_load_words_filters_and_deduplicates(tmp_path):
    source = tmp_path / "words.txt"
    source.write_text(
        "Apple\nBANANA\na\nxy\napp1e\napple\n  kiwi  \n", encoding="utf-8"
    )
    assert hangman.load_words(source) == ["apple", "banana", "kiwi"]


def test_load_words_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        hangman.load_words(tmp_path / "missing.txt")


def test_load_words_with_no_usable_words_raises(tmp_path):
    source = tmp_path / "words.txt"
    source.write_text("a\nI\n12\n", encoding="utf-8")
    with pytest.raises(ValueError):
        hangman.load_words(source)


def test_choose_word_is_deterministic_with_seeded_rng():
    words = ["alpha", "bravo", "charlie", "delta", "echo"]
    first = hangman.choose_word(words, random.Random(42))
    second = hangman.choose_word(words, random.Random(42))
    assert first == second
    assert first in words


def test_choose_word_rejects_empty_list():
    with pytest.raises(ValueError):
        hangman.choose_word([])


def test_real_words_file_loads():
    words = hangman.load_words(_REPO_ROOT / "task_01_hangman" / "words.txt")
    assert len(words) > 9000
    assert "the" in words
    assert all(word.isalpha() and len(word) >= 3 for word in words)


# --- Terminal interaction ----------------------------------------------------


def test_play_game_win_path():
    fake_input, printed, fake_print = scripted(["p", "y", "t", "h", "o", "n"])
    won = hangman.play_game("python", input_fn=fake_input, print_fn=fake_print)
    assert won is True
    assert any("Congratulations" in line for line in printed)


def test_play_game_loss_reveals_word():
    fake_input, printed, fake_print = scripted(["a", "b", "c", "d", "e", "f"])
    won = hangman.play_game("python", input_fn=fake_input, print_fn=fake_print)
    assert won is False
    assert any("python" in line and "hidden word was" in line for line in printed)


def test_play_game_duplicate_and_invalid_messages_are_free():
    fake_input, printed, fake_print = scripted(["p", "p", "1", "y", "t", "h", "o", "n"])
    won = hangman.play_game("python", input_fn=fake_input, print_fn=fake_print)
    assert won is True
    assert any("already guessed" in line for line in printed)
    assert any("exactly one letter" in line for line in printed)


def test_play_game_handles_eof_gracefully():
    printed: list[str] = []

    def eof_input(prompt: str = "") -> str:
        raise EOFError

    won = hangman.play_game("python", input_fn=eof_input, print_fn=printed.append)
    assert won is False
    assert any("Input ended" in line for line in printed)


def test_run_session_replay_then_quit():
    # Round 1: guess p, y (wins "py"); replay "y".
    # Round 2: guess p, y, t, h, o, n (wins "python"); replay "no".
    inputs = iter(["p", "y", "y", "p", "y", "t", "h", "o", "n", "no"])
    printed: list[str] = []
    words = iter(["py", "python"])
    hangman.run_session(
        lambda: next(words),
        input_fn=lambda prompt="": next(inputs),
        print_fn=printed.append,
    )
    assert sum("Welcome to Hangman!" in line for line in printed) == 2
    assert any("Thanks for playing!" in line for line in printed)
