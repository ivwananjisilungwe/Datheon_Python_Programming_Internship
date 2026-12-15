"""Tests for DATHEON-PY-04 (task_04_chatbot/chatbot.py)."""

import importlib.util
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[1]
_MODULE_PATH = _REPO_ROOT / "task_04_chatbot" / "chatbot.py"
_spec = importlib.util.spec_from_file_location("chatbot", _MODULE_PATH)
assert _spec is not None and _spec.loader is not None
chatbot_mod = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("chatbot", chatbot_mod)
_spec.loader.exec_module(chatbot_mod)

Chatbot = chatbot_mod.Chatbot
Intent = chatbot_mod.Intent
Stage = chatbot_mod.Stage

FAQ_PATH = _REPO_ROOT / "task_04_chatbot" / "sample_faq.json"


@pytest.fixture()
def bot() -> Chatbot:
    return Chatbot(chatbot_mod.load_faq(FAQ_PATH))


# --- Normalisation ------------------------------------------------------------


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("  Hello   WORLD  ", "hello world"),
        ("What are your HOURS?", "what are your hours"),
        ("thanks!!!", "thanks"),
        ("", ""),
        ("   ", ""),
    ],
)
def test_normalize(raw, expected):
    assert chatbot_mod.normalize(raw) == expected


# --- Intent detection -----------------------------------------------------------


def test_detect_greeting():
    assert Intent.GREETING in chatbot_mod.detect_intents("hello there")


def test_detect_business_hours():
    assert Intent.BUSINESS_HOURS in chatbot_mod.detect_intents(
        "what are your opening hours"
    )


def test_word_boundaries_prevent_substring_matches():
    # "hi" inside "this"/"history" must not greet; "exit" inside
    # "existing" must not end the chat.
    detected = chatbot_mod.detect_intents("this history of existing systems")
    assert Intent.GREETING not in detected
    assert Intent.GOODBYE not in detected


def test_detect_multiple_intents_in_priority_order():
    detected = chatbot_mod.detect_intents("hello, hours and price?")
    assert detected[0] == Intent.BUSINESS_HOURS  # priority order, not text order
    assert Intent.PRICING in detected
    assert Intent.GREETING in detected


@pytest.mark.parametrize("word", ["bye", "exit", "quit", "goodbye"])
def test_exit_words_detected(word):
    assert Intent.GOODBYE in chatbot_mod.detect_intents(word)


def test_help_me_is_support_not_help():
    detected = chatbot_mod.detect_intents("help me please")
    assert Intent.SUPPORT in detected
    assert Intent.HELP not in detected


# --- Responses ---------------------------------------------------------------------


def test_greeting_response(bot: Chatbot):
    response = bot.respond("Hello!")
    assert Intent.GREETING in response.intents
    assert "Hello" in response.text
    assert not response.should_exit


def test_business_hours_uses_dataset_answer(bot: Chatbot):
    response = bot.respond("What are your hours of operation?")
    assert Intent.BUSINESS_HOURS in response.intents
    assert "9:00 AM to 6:00 PM" in response.text


def test_case_insensitive_matching(bot: Chatbot):
    response = bot.respond("WHAT ARE YOUR HOURS?")
    assert Intent.BUSINESS_HOURS in response.intents


def test_faq_matching_certificate_question(bot: Chatbot):
    response = bot.respond("When will I receive my certificate?")
    assert "3-5 business days" in response.text


def test_faq_matching_submission_question(bot: Chatbot):
    response = bot.respond("How do I submit my internship project?")
    assert Intent.FAQ in response.intents or "Student Workspace" in response.text


def test_pricing_and_product_intents(bot: Chatbot):
    assert "no enrolment" in bot.respond("how much does it cost?").text
    assert "Hangman" in bot.respond("tell me about the internship tasks").text


def test_contact_intent(bot: Chatbot):
    response = bot.respond("How can I contact you?")
    assert Intent.CONTACT in response.intents
    assert "@datheon.in" in response.text


def test_thanks_intent(bot: Chatbot):
    assert "welcome" in bot.respond("thanks!").text.lower()


def test_unknown_query_falls_back(bot: Chatbot):
    response = bot.respond("flibberty gibbet oscillating zanzibar")
    assert Intent.UNKNOWN in response.intents
    assert "help" in response.text.lower()


def test_empty_input_reprompts(bot: Chatbot):
    response = bot.respond("   ")
    assert response.intents == ()
    assert not response.should_exit
    assert bot.turns == 0  # empty input does not count as a turn


def test_multi_intent_single_reply(bot: Chatbot):
    response = bot.respond("Hello! What are your hours, and how much does it cost?")
    # All three intents answered in ONE reply, greeting first.
    assert response.text.startswith("Hello!")
    assert "9:00 AM" in response.text
    assert "no enrolment" in response.text
    for intent in (Intent.GREETING, Intent.BUSINESS_HOURS, Intent.PRICING):
        assert intent in response.intents


def test_thanks_and_bye_combined_then_exit(bot: Chatbot):
    response = bot.respond("thanks, bye!")
    assert response.should_exit
    assert "welcome" in response.text.lower()
    assert "Goodbye" in response.text


@pytest.mark.parametrize("word", ["bye", "exit", "quit"])
def test_exit_commands_end_conversation(bot: Chatbot, word):
    response = bot.respond(word)
    assert response.should_exit
    assert response.stage is Stage.EXIT


# --- Conversation state --------------------------------------------------------------


def test_stage_transitions(bot: Chatbot):
    assert bot.stage is Stage.GREETING
    bot.respond("hello")
    assert bot.stage is Stage.INTENT
    bot.respond("what are your hours?")
    assert bot.stage is Stage.RESOLUTION
    bot.respond("bye")
    assert bot.stage is Stage.EXIT


def test_turn_count_and_last_intents_tracked(bot: Chatbot):
    bot.respond("hello")
    bot.respond("what are your hours?")
    assert bot.turns == 2
    assert Intent.BUSINESS_HOURS in bot.last_intents


def test_terminal_loop_until_exit(bot: Chatbot):
    replies = iter(["hello", "what are your hours?", "bye"])
    printed: list[str] = []
    chatbot_mod.run_chat(
        bot, input_fn=lambda prompt="": next(replies), print_fn=printed.append
    )
    assert any("Bot: Hello!" in line for line in printed)
    assert any("9:00 AM" in line for line in printed)
    assert any("Goodbye" in line for line in printed)


def test_terminal_loop_eof_exits_gracefully(bot: Chatbot):
    printed: list[str] = []

    def eof_input(prompt: str = "") -> str:
        raise EOFError

    chatbot_mod.run_chat(bot, input_fn=eof_input, print_fn=printed.append)
    assert any("Goodbye" in line for line in printed)


# --- Dataset loading / validation ---


def test_load_official_dataset():
    dataset = chatbot_mod.load_faq(FAQ_PATH)
    assert len(dataset.greetings) >= 1
    assert len(dataset.faqs) == 3
    questions = [f.question for f in dataset.faqs]
    assert any("hours" in q.lower() for q in questions)


def test_load_missing_dataset(tmp_path):
    with pytest.raises(FileNotFoundError):
        chatbot_mod.load_faq(tmp_path / "missing.json")


def test_load_malformed_json(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError, match="not valid JSON"):
        chatbot_mod.load_faq(bad)


def test_load_rejects_missing_fields(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text(
        '{"greetings": ["hi"], "faqs": [{"question": "q?"}]}', encoding="utf-8"
    )
    with pytest.raises(ValueError, match="answer"):
        chatbot_mod.load_faq(bad)


def test_load_rejects_duplicate_questions(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text(
        '{"greetings": ["hi"], "faqs": ['
        '{"question": "Hours?", "answer": "9-5"},'
        '{"question": "hours", "answer": "10-6"}]}',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="duplicate"):
        chatbot_mod.load_faq(bad)


def test_load_rejects_empty_greetings(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text(
        '{"greetings": [], "faqs": [{"question": "q?", "answer": "a"}]}',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="greetings"):
        chatbot_mod.load_faq(bad)


def test_main_missing_faq_returns_1(capsys, tmp_path):
    assert chatbot_mod.main(["--faq", str(tmp_path / "missing.json")]) == 1
    assert "Could not load FAQ" in capsys.readouterr().err
