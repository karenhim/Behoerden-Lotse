"""Zwei Schreiben, ein Antrag: offene Nachweise, Eingangsbestätigungen und Fristherkunft.

Reine Funktionen ohne Datenbank und ohne Netz. Der Kern lädt die bestätigten Karten eines
Antrags und übergibt sie als `letters`; hier wird nur gelesen, nichts gespeichert.

Regeln (D-01 bis D-04, T-02-11):

* Ein Nachweis ist nur erledigt, wenn ein späteres Schreiben desselben Antrags ihn in einem
  eigenen Satz als eingegangen meldet und genau eine offene Aufgabe fachlich dazu passt.
  Mehrdeutige Treffer ändern nichts.
* Eine Frist stammt aus dem Schreiben, das sie nennt. Fehlt sie im Folgeschreiben, gilt sie nur
  bei einem ausdrücklichen Bezug („Frist aus unserem Schreiben vom 8. April“) auf genau ein
  Schreiben desselben Antrags, in dem genau eine passende Aufgabe eine belegte Frist trägt.
  Ein Bezugsdatum selbst ist nie eine Frist.
* Wurde der Erstbrief erst nach dem Folgeschreiben bestätigt, bleibt die Frist ein Vorschlag
  (`suggested`) und zählt nicht als belegte Frist.

Eingabe je Schreiben: id, date (ISO oder None), order (Reihenfolge der Bestätigung), text
(geschwärzter Brieftext) und tasks mit id, action, deadline, basis ('evidence', 'unevidenced',
'none') und evidence (Zeilen mit role, quote, start, stop, letter_id, letter_date).
"""
import re
from datetime import date
from difflib import SequenceMatcher

MONTHS = ["januar", "februar", "märz", "april", "mai", "juni", "juli", "august", "september",
          "oktober", "november", "dezember"]
_MONTH_NUMBER = {name: number for number, name in enumerate(MONTHS, 1)}
_MONTH_NUMBER["maerz"] = 3

# Wortteile, die nur die Art eines Dokuments nennen, nicht welches es ist.
_GENERIC = ("bescheinigung", "erklärung", "nachweis", "unterlagen", "unterlage",
            "kopie", "antrag", "formular")
_STOP = {"sommersemester", "wintersemester", "semester", "eingegangen", "weiterhin", "benötigen",
         "bitte", "ihre", "ihren", "ihrer", "ihres", "eines", "einer", "einen", "liegt", "liegen",
         "fehlt", "vorgang", "dieses", "diese", "diesen", "dafür", "beide", "beiden", "bereits",
         "noch", "sowie"}
_FORMBLATT = re.compile(r"formblatt\s*(\d+)", re.I)
_WORD = re.compile(r"[^\W\d_]+", re.U)
_MIN_COMMON = 8  # gemeinsamer Wortteil, ab dem zwei Dokumentnamen als gleich gelten

_SENTENCE_END = re.compile(r"(?<!\d)[.!?](?=\s|$)|\n")
_RECEIPT = re.compile(r"\beingegangen\b|\bliegt?\s+(?:uns|bei\s+uns)\s+vor\b|"
                      r"\bliegen\s+(?:uns|bei\s+uns)\s+vor\b", re.I)
_NEGATION = re.compile(r"\b(?:nicht|kein\w*|fehlt|fehlen|noch\s+nicht)\b", re.I)
_REFERENCE = re.compile(
    r"\b(?:Schreiben|Brief|Anschreiben|Bescheid|Mitteilung)\s+vom\s+(\d{1,2})\.\s*"
    r"(" + "|".join(MONTHS + ["maerz"]) + r"|\d{1,2}\.)(?:\s*(\d{4}))?", re.I)


def doc_keys(text):
    """Kennwörter eines Dokuments: Wörter ohne Art-Zusätze, dazu `formblatt<N>`."""
    keys = {f"formblatt{n}" for n in _FORMBLATT.findall(text or "")}
    for word in _WORD.findall((text or "").casefold()):
        if word in _STOP or word == "formblatt":
            continue
        for part in _GENERIC:
            word = word.replace(part, "")
        if len(word) >= 6 and word not in _STOP:
            keys.add(word)
    return keys


def same_document(a, b):
    """Gehören zwei Kennwortmengen fachlich zum selben Dokument?"""
    sheets = ({k for k in a if k.startswith("formblatt")}, {k for k in b if k.startswith("formblatt")})
    if sheets[0] and sheets[1] and sheets[0] != sheets[1]:
        return False  # verschiedene Formblätter
    if sheets[0] & sheets[1]:
        return True
    for x in a:
        for y in b:
            if x.startswith("formblatt") or y.startswith("formblatt"):
                continue
            if x == y:
                return True
            match = SequenceMatcher(None, x, y, autojunk=False).find_longest_match(0, len(x), 0, len(y))
            if match.size >= _MIN_COMMON:
                return True
    return False


def _sentences(text):
    """(start, stop) jedes nichtleeren Satzes; ein Satzzeichen am Ende gehört dazu."""
    spans, start = [], 0
    for end in _SENTENCE_END.finditer(text):
        spans.append((start, end.start() if end.group() == "\n" else end.end()))
        start = end.end()
    spans.append((start, len(text)))
    return [(s, e) for s, e in spans if text[s:e].strip()]


def find_receipts(text):
    """Sätze, die den Eingang eines Nachweises melden (nicht verneint), mit Kennwörtern."""
    found = []
    for start, stop in _sentences(text):
        quote = text[start:stop].strip()
        if _RECEIPT.search(quote) and not _NEGATION.search(quote):
            start += text[start:stop].index(quote)
            found.append({"quote": quote, "start": start, "stop": start + len(quote),
                          "keys": doc_keys(quote)})
    return found


def find_references(text):
    """Sätze mit ausdrücklichem Fristbezug auf ein früheres Schreiben: Tag, Monat, Jahr oder None."""
    found = []
    for start, stop in _sentences(text):
        quote = text[start:stop].strip()
        if "frist" not in quote.casefold():
            continue
        hit = _REFERENCE.search(quote)
        if not hit:
            continue
        month_raw = hit.group(2).casefold()
        # Nur die Zahlform endet auf einen Punkt. Ein unbekannter Name ist möglich, weil re.I
        # „i“ auch auf U+0131 und U+0130 passen lässt.
        month = (int(month_raw[:-1]) if month_raw.endswith(".")
                 else _MONTH_NUMBER.get(month_raw, 0))
        if not 1 <= month <= 12:  # OCR- oder Tippfehler: kein deutbarer Verweis, nichts erfinden
            continue
        start += text[start:stop].index(quote)
        found.append({"quote": quote, "start": start, "stop": start + len(quote),
                      "day": int(hit.group(1)), "month": month,
                      "year": int(hit.group(3)) if hit.group(3) else None,
                      "label": f"{int(hit.group(1))}. {MONTHS[month - 1].capitalize()}"
                               + (f" {hit.group(3)}" if hit.group(3) else "")})
    return found


def _reference_date(ref, letter_date):
    """Das gemeinte Datum: mit Jahr eindeutig, sonst das jüngste vor dem Briefdatum."""
    if ref["year"]:
        years = [ref["year"]]
    elif letter_date:
        base = date.fromisoformat(letter_date).year
        years = [base, base - 1]
    else:
        return None
    for year in years:
        try:
            day = date(year, ref["month"], ref["day"])
        except ValueError:
            continue
        if letter_date is None or day < date.fromisoformat(letter_date):
            return day.isoformat()
    return None


def _paragraph(text, position):
    start = max((m.end() for m in re.finditer(r"\n\s*\n", text[:position])), default=0)
    end = re.search(r"\n\s*\n", text[position:])
    return start, position + end.start() if end else len(text)


def _task_reference(letter, task):
    """Der Fristbezug im Absatz der Aufgabe, wenn genau ein Datum bezeichnet wird."""
    action = _evidence(task, "action")
    if not action:
        return None
    first, last = _paragraph(letter["text"], action["start"])
    refs = [r for r in find_references(letter["text"]) if first <= r["start"] < last]
    dates = {(r["day"], r["month"], r["year"]) for r in refs}
    return refs[0] if len(dates) == 1 else None


def _evidence(task, role):
    return next((e for e in task["evidence"] if e["role"] == role), None)


def _source(entry):
    return None if not entry else {"letter_id": entry["letter_id"],
                                   "letter_date": entry["letter_date"], "quote": entry["quote"]}


def _sorted(letters):
    return sorted(letters, key=lambda letter: (letter["date"] or "9999-12-31", letter["order"]))


def build_status(letters):
    """Offene und erledigte Nachweise eines Antrags, Fristen aufsteigend (D-04).

    Rückgabe: `open_with_deadline` (belegte Frist, früheste zuerst), `open_unknown` („Frist
    noch zu klären“, Aufgaben mit Vorschlag oder ohne Datum) und `received`.
    """
    ordered = _sorted(letters)
    by_id = {letter["id"]: letter for letter in ordered}
    chain = []
    for letter in ordered:
        for receipt in find_receipts(letter["text"]):  # nur frühere Schreiben sind in `chain`
            hits = [o for o in chain if o["state"] == "open" and same_document(o["keys"], receipt["keys"])]
            if len(hits) == 1:
                hits[0]["state"] = "received"
                hits[0]["receipt"] = {"letter_id": letter["id"], "letter_date": letter["date"],
                                      "quote": receipt["quote"]}
        for task in letter["tasks"]:
            keys = doc_keys(task["action"])
            same = [o for o in chain if o["letter_id"] != letter["id"]  # nie zwei Aufgaben eines Briefs
                    and same_document(o["keys"], keys)]
            if len(same) == 1:  # dieselbe Aufgabe im Folgeschreiben: sie ersetzt die frühere
                obligation = same[0]
            else:
                obligation = {}
                chain.append(obligation)
            obligation.update(_obligation(letter, task, keys, ordered, by_id))
    for obligation in chain:
        obligation.pop("keys")
    return {"open_with_deadline": sorted((o for o in chain if o["state"] == "open"
                                          and o["deadline_state"] == "evidenced"),
                                         key=lambda o: o["deadline"]),
            "open_unknown": [o for o in chain if o["state"] == "open"
                             and o["deadline_state"] != "evidenced"],
            "received": [o for o in chain if o["state"] == "received"]}


def _obligation(letter, task, keys, ordered, by_id):
    entry = {"task_id": task["id"], "action": task["action"], "keys": keys, "state": "open",
             "receipt": None, "letter_id": letter["id"], "deadline": None,
             "deadline_state": "unknown", "suggested_deadline": None, "deadline_evidence": None,
             "export": None, "reference": None, "action_evidence": _source(_evidence(task, "action"))}
    if task["deadline"] and task["basis"] == "evidence":
        entry.update(deadline=task["deadline"], deadline_state="evidenced",
                     deadline_evidence=_source(_evidence(task, "deadline")),
                     export={"letter_id": letter["id"], "task_id": task["id"]})
    elif task["deadline"]:
        entry.update(deadline_state="unevidenced", suggested_deadline=task["deadline"])
    else:
        ref = _task_reference(letter, task)
        if ref:
            entry["reference"] = _resolve(letter, task, keys, ref, ordered, by_id, entry)
    return entry


def _resolve(letter, task, keys, ref, ordered, by_id, entry):
    """Den Fristbezug auf ein Schreiben desselben Antrags auflösen (D-03)."""
    wanted = _reference_date(ref, letter["date"])
    info = {"quote": ref["quote"], "label": ref["label"], "date": wanted, "state": "missing",
            "target_letter_id": None}
    if not wanted:
        return info
    targets = [t for t in ordered if t["date"] == wanted and t["id"] != letter["id"]]
    if len(targets) > 1:
        info["state"] = "ambiguous"
        return info
    if not targets:
        return info
    target = targets[0]
    info["target_letter_id"] = target["id"]
    tasks = [t for t in target["tasks"] if same_document(doc_keys(t["action"]), keys)]
    if len(tasks) != 1 or not tasks[0]["deadline"] or tasks[0]["basis"] != "evidence":
        info["state"] = "no_deadline" if len(tasks) == 1 else "ambiguous"
        return info
    found = tasks[0]
    source = _source(_evidence(found, "deadline"))
    if source is None:
        info["state"] = "no_deadline"
        return info
    entry["deadline_evidence"] = source
    entry["export"] = {"letter_id": target["id"], "task_id": found["id"]}
    late = by_id[target["id"]]["order"] > letter["order"]  # Erstbrief erst nach dem Folgeschreiben
    if late and by_id[target["id"]].get("added_for") != wanted:  # nicht gezielt dafür ergänzt
        info["state"] = "suggested"
        entry.update(deadline_state="suggested", suggested_deadline=found["deadline"], export=None)
    else:
        info["state"] = "resolved"
        entry.update(deadline=found["deadline"], deadline_state="evidenced")
    return info
