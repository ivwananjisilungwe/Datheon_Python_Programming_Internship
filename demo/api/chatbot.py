"""Rule-based interactive terminal assistant / chatbot (DATHEON-PY-04).

A deterministic, rule-based assistant — no ML, no network, no trained
model. User input is normalised, matched against regex intents (with word
boundaries), and answered from intent rules plus a validated FAQ dataset
(``sample_faq.json``, the Datheon-provided sample). Multiple intents in
one message are all answered, in a fixed priority order, in a single
reply. This is intentionally *not* marketed as AI: it is a transparent
pattern-matching program whose behaviour can be fully unit tested.

Run it with::

    python task_04_chatbot/chatbot.py
    python task_04_chatbot/chatbot.py --faq path/to/faq.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

DEFAULT_FAQ = Path(__file__).with_name("sample_faq.json")

EXIT_WORDS = ("bye", "exit", "quit")

_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "are",
        "do",
        "does",
        "how",
        "i",
        "is",
        "it",
        "me",
        "my",
        "the",
        "what",
        "when",
        "where",
        "you",
        "your",
    }
)


class Intent(StrEnum):
    """User intents, declared in response-priority order."""

    GOODBYE = "goodbye"
    THANKS = "thanks"
    BUSINESS_HOURS = "business_hours"
    PRICING = "pricing"
    CONTACT = "contact"
    PRODUCT = "product"
    SUPPORT = "support"
    HELP = "help"
    GREETING = "greeting"
    FAQ = "faq"
    UNKNOWN = "unknown"


# Regex per intent. \b word boundaries prevent accidental substring hits
# ("hi" inside "this", "exit" inside "existing"). HELP excludes "help me"
# so SUPPORT (listed earlier in priority) owns that phrasing.
INTENT_PATTERNS: tuple[tuple[Intent, re.Pattern[str]], ...] = (
    (Intent.GOODBYE, re.compile(r"\b(bye|goodbye|exit|quit)\b")),
    (Intent.THANKS, re.compile(r"\b(thank|thanks|thx)\b")),
    (
        Intent.BUSINESS_HOURS,
        re.compile(r"\b(hours|open|close|closing|timing|timings)\b"),
    ),
    (Intent.PRICING, re.compile(r"\b(price|pricing|cost|fee|fees|charge|charges)\b")),
    (Intent.CONTACT, re.compile(r"\b(contact|email|phone|reach you)\b")),
    (
        Intent.PRODUCT,
        re.compile(r"\b(product|products|course|internship|program|programs|tasks?)\b"),
    ),
    (
        Intent.SUPPORT,
        re.compile(r"\b(support|help me|problem|issue|error|broken|not working)\b"),
    ),
    (Intent.HELP, re.compile(r"\bhelp\b(?! me\b)|\bwhat can you do\b|\boptions?\b")),
    (
        Intent.GREETING,
        re.compile(r"\b(hello|hi|hey|good morning|good afternoon|good evening)\b"),
    ),
)

# Presentation order for combined replies: greetings first (natural),
# then the remaining intents in priority order.
_CONTENT_ORDER: tuple[Intent, ...] = (
    Intent.BUSINESS_HOURS,
    Intent.PRICING,
    Intent.CONTACT,
    Intent.PRODUCT,
    Intent.SUPPORT,
    Intent.HELP,
    Intent.THANKS,
)


class Stage(StrEnum):
    """Conversation stages: greeting -> intent -> resolution -> exit."""

    GREETING = "greeting"
    INTENT = "intent"
    RESOLUTION = "resolution"
    EXIT = "exit"


@dataclass(frozen=True)
class FaqEntry:
    """One FAQ question/answer pair from the dataset."""

    question: str
    answer: str


@dataclass(frozen=True)
class FaqDataset:
    """Validated FAQ dataset (greeting phrases + Q&A entries)."""

    greetings: tuple[str, ...]
    faqs: tuple[FaqEntry, ...]


@dataclass(frozen=True)
class Response:
    """One chatbot reply with the intents that produced it."""

    text: str
    intents: tuple[Intent, ...]
    should_exit: bool
    stage: Stage


def normalize(text: str) -> str:
    """Normalise user input: lowercase, collapse whitespace, trim edges."""
    collapsed = " ".join(text.strip().lower().split())
    return collapsed.strip(" .!?")


def _tokens(text: str) -> set[str]:
    """Content tokens of *text* (stopwords removed) for FAQ matching."""
    words = re.findall(r"[a-z0-9']+", text.lower())
    return {w for w in words if w not in _STOPWORDS and len(w) > 1}


def load_faq(path: Path) -> FaqDataset:
    """Load and validate an FAQ JSON dataset.

    Expected shape: ``{"greetings": [str, ...], "faqs": [{"question": str,
    "answer": str}, ...]}``. Raises FileNotFoundError for a missing file
    and ValueError (with context) for malformed JSON, wrong structure,
    empty/duplicated questions, or missing answers.
    """
    raw = path.read_text(encoding="utf-8")  # FileNotFoundError propagates
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("FAQ dataset must be a JSON object")
    greetings_raw = data.get("greetings")
    if (
        not isinstance(greetings_raw, list)
        or not greetings_raw
        or not all(isinstance(g, str) and g.strip() for g in greetings_raw)
    ):
        raise ValueError(
            "FAQ dataset must contain a non-empty 'greetings' list of strings"
        )
    faqs_raw = data.get("faqs")
    if not isinstance(faqs_raw, list) or not faqs_raw:
        raise ValueError("FAQ dataset must contain a non-empty 'faqs' list")
    faqs: list[FaqEntry] = []
    seen_questions: set[str] = set()
    for index, entry in enumerate(faqs_raw):
        if not isinstance(entry, dict):
            raise ValueError(f"faqs[{index}] must be an object with question/answer")
        question = entry.get("question")
        answer = entry.get("answer")
        if not isinstance(question, str) or not question.strip():
            raise ValueError(f"faqs[{index}] has a missing/empty 'question'")
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError(f"faqs[{index}] has a missing/empty 'answer'")
        key = normalize(question)
        if key in seen_questions:
            raise ValueError(f"duplicate FAQ question: {question!r}")
        seen_questions.add(key)
        faqs.append(FaqEntry(question=question.strip(), answer=answer.strip()))
    return FaqDataset(
        greetings=tuple(g.strip() for g in greetings_raw),
        faqs=tuple(faqs),
    )


def detect_intents(normalized: str) -> list[Intent]:
    """Return every intent whose regex matches, in priority order."""
    return [intent for intent, pattern in INTENT_PATTERNS if pattern.search(normalized)]


class Chatbot:
    """Stateful rule-based assistant over a validated FaqDataset."""

    def __init__(self, dataset: FaqDataset) -> None:
        self.dataset = dataset
        self.stage = Stage.GREETING
        self.turns = 0
        self.last_intents: tuple[Intent, ...] = ()

    def match_faq(self, normalized: str) -> FaqEntry | None:
        """Best-overlap FAQ entry for *normalized*, or None if no overlap."""
        query_tokens = _tokens(normalized)
        if not query_tokens:
            return None
        best: FaqEntry | None = None
        best_score = 0
        for entry in self.dataset.faqs:
            score = len(query_tokens & _tokens(entry.question))
            if score > best_score:  # strict: first entry wins ties (deterministic)
                best, best_score = entry, score
        return best

    def _hours_answer(self) -> str:
        """Business-hours answer, preferring the dataset's own FAQ entry."""
        for entry in self.dataset.faqs:
            if "hour" in entry.question.lower():
                return entry.answer
        return "We operate Monday through Friday from 9:00 AM to 6:00 PM IST."

    def _intent_response(self, intent: Intent) -> str:
        if intent is Intent.BUSINESS_HOURS:
            return self._hours_answer()
        if intent is Intent.PRICING:
            return (
                "This internship has no enrolment or evaluation fee. "
                "For other programmes, please contact us."
            )
        if intent is Intent.CONTACT:
            return "You can reach the Datheon team at administrator@datheon.in."
        if intent is Intent.PRODUCT:
            return (
                "This is the Datheon Python Programming Internship: four "
                "tasks (Hangman game, stock portfolio tracker, file "
                "organizer, terminal chatbot), of which at least two or "
                "three must be completed for certification."
            )
        if intent is Intent.SUPPORT:
            return (
                "I'm a rule-based assistant, so I can't debug arbitrary "
                "problems — but I can answer questions about hours, the "
                "internship tasks, pricing and contacts. Type 'help' to "
                "see everything I understand."
            )
        if intent is Intent.HELP:
            return (
                "I can help with: opening hours, internship tasks and "
                "submission, pricing, and contact details. "
                "Try asking 'What are your hours?' or type 'bye' to exit."
            )
        if intent is Intent.THANKS:
            return "You're welcome!"
        raise ValueError(f"no canned response for intent {intent}")

    def respond(self, raw_text: str) -> Response:
        """Produce a reply to one user message and advance the stage.

        Stage transitions: GREETING --first non-exit reply--> INTENT
        --intent-bearing reply--> RESOLUTION --goodbye intent--> EXIT.
        Empty input gets a re-prompt hint and does not advance the stage.
        """
        normalized = normalize(raw_text)
        if not normalized:
            return Response(
                text="Please type a question, or 'help' to see what I can do.",
                intents=(),
                should_exit=False,
                stage=self.stage,
            )

        detected = detect_intents(normalized)
        parts: list[Intent] = []
        texts: list[str] = []

        if Intent.GREETING in detected:
            texts.append("Hello! How can I help you today?")
            parts.append(Intent.GREETING)
        for intent in _CONTENT_ORDER:
            if intent in detected:
                texts.append(self._intent_response(intent))
                parts.append(intent)

        faq_entry = self.match_faq(normalized)
        if (
            faq_entry is not None
            and Intent.BUSINESS_HOURS not in detected
            and Intent.FAQ not in parts
        ):
            texts.append(faq_entry.answer)
            parts.append(Intent.FAQ)

        should_exit = Intent.GOODBYE in detected
        if should_exit:
            texts.append("Goodbye! Thanks for chatting.")
            parts.append(Intent.GOODBYE)

        if not texts:
            texts.append(
                "I'm not sure I understood that. Try asking about opening "
                "hours, the internship tasks, pricing, or type 'help'."
            )
            parts.append(Intent.UNKNOWN)

        self.turns += 1
        self.last_intents = tuple(parts)
        if should_exit:
            self.stage = Stage.EXIT
        elif self.stage is Stage.GREETING:
            self.stage = Stage.INTENT
        elif parts and parts != [Intent.GREETING]:
            self.stage = Stage.RESOLUTION
        return Response(
            text=" ".join(texts),
            intents=tuple(parts),
            should_exit=should_exit,
            stage=self.stage,
        )


def run_chat(
    chatbot: Chatbot,
    input_fn: Callable[[str], str] = input,
    print_fn: Callable[[str], None] = print,
) -> None:
    """Run the terminal conversation loop until exit/EOF."""
    print_fn("Datheon Assistant (rule-based). Type 'help' or 'bye'.")
    while True:
        try:
            raw = input_fn("You: ")
        except EOFError:
            print_fn("Bot: Goodbye! Thanks for chatting.")
            return
        response = chatbot.respond(raw)
        print_fn(f"Bot: {response.text}")
        if response.should_exit:
            return


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point. Returns a process exit code."""
    parser = argparse.ArgumentParser(description="Rule-based terminal chatbot.")
    parser.add_argument(
        "--faq",
        type=Path,
        default=DEFAULT_FAQ,
        help=f"FAQ JSON dataset (default: {DEFAULT_FAQ.name} beside this script)",
    )
    args = parser.parse_args(argv)

    try:
        dataset = load_faq(args.faq)
    except (OSError, ValueError) as exc:
        print(f"Could not load FAQ dataset {args.faq}: {exc}", file=sys.stderr)
        return 1

    try:
        run_chat(Chatbot(dataset))
    except KeyboardInterrupt:
        print("\nGoodbye! Thanks for chatting.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


# --- Vercel serverless handler (demo) ---
import json as _json
from http.server import BaseHTTPRequestHandler as _BaseRequestHandler

_FAQ_DATA = {
    "greetings": ["hello", "hi", "hey", "good morning", "good afternoon"],
    "faqs": [
        {
            "question": "What are your hours of operation?",
            "answer": "We operate Monday through Friday from 9:00 AM to 6:00 PM IST.",
        },
        {
            "question": "How do I submit my internship project?",
            "answer": "You can submit your public GitHub repository link through your Student Workspace.",
        },
        {
            "question": "When will I receive my certificate?",
            "answer": "Certificates are reviewed and issued within 3-5 business days after your code review.",
        },
    ],
}


def _demo_dataset():
    return FaqDataset(
        greetings=tuple(_FAQ_DATA["greetings"]),
        faqs=tuple(
            FaqEntry(question=e["question"], answer=e["answer"])
            for e in _FAQ_DATA["faqs"]
        ),
    )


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
        self._send({"ok": True, "service": "chatbot"})

    def do_POST(self):
        try:
            data = self._read()
            bot = Chatbot(_demo_dataset())
            try:
                bot.stage = Stage(str(data.get("stage", "greeting")))
            except ValueError:
                bot.stage = Stage.GREETING
            try:
                bot.turns = int(data.get("turns", 0))
            except (TypeError, ValueError):
                bot.turns = 0
            resp = bot.respond(str(data.get("message", "")))
            self._send(
                {
                    "text": resp.text,
                    "intents": [str(i) for i in resp.intents],
                    "should_exit": resp.should_exit,
                    "stage": str(resp.stage),
                    "turns": bot.turns,
                }
            )
        except Exception as exc:
            self._send({"error": str(exc)}, status=400)

    def log_message(self, *args):
        pass
