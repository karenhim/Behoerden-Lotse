"""Extraction agent: masked letter text -> sender, deadline, action (+ confidence).

The prompt is built from four parts, in this order:
  1. the harness's base prompt (system)
  2. the harness's learned rules
  3. up to k similar past corrections from memory
  4. the letter itself
If the prompt is over the per-letter token cap, retrieved examples are dropped
first. The letter itself is never cut.
"""
import json

from config import CONFIG
from grader import normalize_date

FIELDS = ("sender", "deadline", "action")
LETTER_TYPES = ["finanzamt", "buergeramt", "krankenkasse", "rundfunkbeitrag", "jobcenter",
                "einwanderung", "other"]
EXCERPT_CHARS = 600

SCHEMA = {
    "type": "object",
    "properties": {
        "sender": {"type": "string"},
        "deadline": {"anyOf": [{"type": "string"}, {"type": "null"}]},
        "action": {"type": "string"},
        "letter_type": {"type": "string", "enum": LETTER_TYPES},
        "confidence": {
            "type": "object",
            "properties": {f: {"type": "number"} for f in FIELDS},
            "required": list(FIELDS),
            "additionalProperties": False,
        },
    },
    "required": ["sender", "deadline", "action", "letter_type", "confidence"],
    "additionalProperties": False,
}


def _object(**fields):
    return {"type": "object", "properties": fields, "required": list(fields),
            "additionalProperties": False}


_TEXT = {"type": "string"}
_CANDIDATE = {"anyOf": [_object(value=_TEXT, quote=_TEXT), {"type": "null"}]}
_EVIDENCE = _object(sender=_CANDIDATE, goal=_CANDIDATE, letter_date=_CANDIDATE,
                    tasks={"type": "array", "items": _object(action=_CANDIDATE, deadline=_CANDIDATE)})
CARD_SCHEMA = _object(**SCHEMA["properties"], evidence=_EVIDENCE)
CARD_PROMPT = """
For the German review card, fill evidence from this letter only. For each value copy a
unique verbatim quote including its context. Use null when unsupported. For sender and
action copy the value verbatim from the quote. Include one task per outstanding document
or action. Pair each with its own deadline only when explicitly applicable. Include the
deadline cue and date in the quote. Dates use YYYY-MM-DD. Distinguish the issuing date
from a reference to an earlier letter. For a BAföG application propose the goal
"BAföG-Förderung erhalten" with a supporting passage. Otherwise describe the evidenced
goal in German. Write all values for the card in German."""


def _located(text, candidate, role):
    if not candidate:
        return None
    quote, value = candidate["quote"], candidate["value"]
    start = text.find(quote)
    if not value.strip() or not quote.strip() or start < 0 or text.find(quote, start + 1) >= 0:
        return None
    if role in {"sender", "action"} and value not in quote:
        return None
    return {"value": value, "role": role, "start": start, "end": start + len(quote),
            "quote": text[start:start + len(quote)]}


def card_evidence(text, evidence):
    card = {role: _located(text, evidence[role], role) for role in ("sender", "goal", "letter_date")}
    card["tasks"] = []
    for task in evidence["tasks"]:
        action = _located(text, task["action"], "action")
        if action:
            card["tasks"].append({"action": action,
                                  "deadline": _located(text, task["deadline"], "deadline")})
    return card


def rules_block(rules):
    if not rules:
        return ""
    return "## Rules learned from past mistakes\n" + "\n".join(f"- {r}" for r in rules) + "\n\n"


def examples_block(examples):
    if not examples:
        return ""
    parts = ["## Similar letters where an earlier answer was corrected"]
    for ex in examples:
        parts.append(
            f"Letter type: {ex['letter_type']}\n"
            f"Excerpt: {ex['masked_text'][:EXCERPT_CHARS]}\n"
            f"Field '{ex['field']}': the wrong answer was {json.dumps(ex['wrong'])}, "
            f"the correct answer is {json.dumps(ex['right'])}.")
    return "\n\n".join(parts) + "\n\n"


def build_messages(harness, letter_text, examples):
    content = (rules_block(harness.rules) + examples_block(examples)
               + f"## Letter\n{letter_text}")
    return [{"role": "user", "content": content}]


def _within_cap(llm, model, system, messages, cap):
    chars = len(system) + sum(len(m["content"]) for m in messages)
    if chars / 3 < cap * 0.7:      # clearly under the cap: skip the counting call
        return True
    return llm.count_tokens(model=model, system=system, messages=messages) <= cap


def extract(letter_text, harness, llm, memory=None, exclude_source=None, *, review_card=False):
    """Returns (prediction, info). prediction has sender/deadline/action/letter_type/confidence.
    info has the examples used, token usage and whether the cap was exceeded."""
    model = CONFIG["models"]["extraction"]
    cap = CONFIG["token_cap_per_letter"]

    examples = []
    if harness.use_memory and memory is not None:
        examples = memory.search(letter_text, k=harness.k, exclude_source=exclude_source)

    system = harness.extraction_prompt + (CARD_PROMPT if review_card else "")
    messages = build_messages(harness, letter_text, examples)
    while examples and not _within_cap(llm, model, system, messages, cap):
        examples = examples[:-1]
        messages = build_messages(harness, letter_text, examples)
    over_cap = not examples and not _within_cap(llm, model, system, messages, cap)

    reply = llm(model=model, system=system, messages=messages, max_tokens=4000 if review_card else 2000,
                effort="low", schema=CARD_SCHEMA if review_card else SCHEMA, purpose="extraction")
    pred = reply.data
    pred["deadline"] = normalize_date(pred.get("deadline"))
    if review_card and "evidence" in pred:
        card = pred["evidence"] = card_evidence(letter_text, pred["evidence"])
        first = next(iter(card["tasks"]), {})
        pred["sender"] = (card["sender"] or {}).get("value", "")
        pred["action"] = first.get("action", {}).get("value", "")
        pred["deadline"] = (first.get("deadline") or {}).get("value")
    pred["confidence"] = {f: max(0.0, min(1.0, float(pred["confidence"].get(f, 0))))
                          for f in FIELDS}
    info = {
        "examples": [{k: e[k] for k in ("id", "letter_type", "field", "similarity")}
                     for e in examples],
        "over_cap": over_cap,
        "usage": [reply.usage],
    }
    return pred, info
