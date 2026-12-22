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
import re
from datetime import date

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
    return {"value": value, "role": role, "start": start, "stop": start + len(quote),
            "quote": text[start:start + len(quote)]}


_MONTHS = "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split()
_DATE = re.compile(r"\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}\.\s*(?:\d{1,2}\.|"
                   + "|".join(_MONTHS) + r")\s*\d{4})\b", re.I)
_DUE_CUE = re.compile(r"(?:\bbis(?:\s+(?:zum|spätestens))?|\bspätestens(?:\s+am)?|"
                      r"\b(?:Abgabe)?frist\s*:)\s*$", re.I)
_BOUNDARY = re.compile(r"\n|;|(?<!\d)[.!?]\s+")


def _quoted_date(entry):
    dates = _DATE.findall(entry["quote"])
    if len(dates) != 1:
        return None
    raw = dates[0]
    for month, name in enumerate(_MONTHS, 1):
        if name.casefold() in raw.casefold():
            day, year = re.split(name, raw, flags=re.I)
            try:
                return date(int(year), month, int(day.strip().rstrip("."))).isoformat()
            except ValueError:
                return None
    return normalize_date(raw.replace(" ", ""))


def _verified_deadline(text, action, deadline):
    if not deadline or _quoted_date(deadline) != deadline["value"]:
        return None
    quote = deadline["quote"]
    before_date = quote[:_DATE.search(quote).start()]
    if not _DUE_CUE.search(before_date):
        return None
    date_pos = deadline["start"] + len(before_date)
    # The action and due date must belong to the same instruction. Separate
    # sentences, list items and clauses can impose different dates.
    start = max((m.end() for m in _BOUNDARY.finditer(text, 0, date_pos)), default=0)
    end = _BOUNDARY.search(text, date_pos)
    stop = end.start() if end else len(text)
    if len(_DATE.findall(text[start:stop])) != 1:
        return None
    action_pos = action["start"] + action["quote"].index(action["value"])
    if start <= action_pos < stop:
        return deadline
    # A shared deadline can follow an immediately preceding numbered list.
    if re.search(r"\b(?:beide[n]?|alle)\s+(?:Unterlagen|Nachweise|Dokumente)\b", before_date, re.I):
        preceding_list = re.search(r"(?:^[ \t]*\d+[.)][ \t]+[^\n]+\n)+\s*\Z", text[:start], re.M)
        if preceding_list and preceding_list.start() <= action_pos < start:
            return deadline
    return None


def card_evidence(text, evidence):
    card = {role: _located(text, evidence[role], role) for role in ("sender", "goal", "letter_date")}
    issued = card["letter_date"]
    if issued:
        start = text.rfind("\n", 0, issued["start"]) + 1
        line = text[start:].split("\n", 1)[0].strip()
        header = re.fullmatch(r"(?:(?:Brief)?Datum\s*:\s*|[\w -]+,\s*(?:den\s+)?)?"
                              + _DATE.pattern, line, re.I)
        if not header or _quoted_date(issued) != issued["value"]:
            card["letter_date"] = None
    card["tasks"] = []
    for task in evidence["tasks"]:
        action = _located(text, task["action"], "action")
        if action:
            due = _located(text, task["deadline"], "deadline")
            card["tasks"].append({"action": action, "deadline": _verified_deadline(text, action, due)})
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
