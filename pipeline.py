"""Ein Brief von Anfang bis Ende: lesen, schwärzen, extrahieren, erklären, Ergebniskarte.

    python pipeline.py gold/samples/finanzamt_01.txt --send
    python pipeline.py brief.jpg --send --store --learn
    python pipeline.py brief.pdf --send --harness v2 --no-memory --lang de

Ohne --send wird nichts gelesen: Der Brief muss zur Analyse an das Modell gesendet
werden. --store speichert die geschwärzte Auswertung, --learn erlaubt zusätzlich, aus
Korrekturen zu lernen (nur zusammen mit --store). Die Originaldatei wird nur gelesen,
nie kopiert; es entstehen keine Ergebnis- oder Kalenderdateien.
"""
import argparse
import time
import uuid

from config import CONFIG
from explainer import explain
from extractor import FIELDS, extract
from harness import load_harness
from llm import LLM
from ocr import read_letter
from privacy import mask


def analyze(path, harness, llm, memory, language=None):
    """Read -> mask -> extract -> explain. Pure: no files written, no database writes."""
    started = time.time()
    masked = mask(read_letter(path, llm))
    pred, info = extract(masked, harness, llm, memory, review_card=True)
    explanation, explain_usage = explain(masked, pred, llm, language)
    usage = info["usage"] + [explain_usage]

    return {
        "id": uuid.uuid4().hex[:10],
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "harness_version": harness.version,
        "letter_type": pred["letter_type"],
        "prediction": {f: pred[f] for f in (*FIELDS, "evidence") if f in pred},
        "confidence": pred["confidence"],
        "explanation": explanation,
        "examples_used": info["examples"],
        "over_token_cap": info["over_cap"],
        "masked_text": masked,
        "tokens": sum(u["input_tokens"] + u["output_tokens"] for u in usage),
        "cost_eur": round(sum(u["cost_eur"] for u in usage), 6),
        "seconds": round(time.time() - started, 1),
    }


def format_card(result):
    p, c = result["prediction"], result["confidence"]
    lines = [
        f"Ergebnis {result['id']}  ({result['letter_type']}, Harness {result['harness_version']})",
        "-" * 60,
        f"Absender  {p['sender']}   [{c['sender']:.0%}]",
        f"Frist     {p['deadline'] or 'keine Frist gefunden'}   [{c['deadline']:.0%}]",
        f"Zu tun    {p['action']}   [{c['action']:.0%}]",
        "",
        result["explanation"]["text"],
        f"({result['explanation']['label']})",
        "-" * 60,
        "Gespeichert (geschwärzt)" if result["saved"] else "Nicht gespeichert",
    ]
    if result["saved"] and p["deadline"]:
        lines.append(f"Kalender: http://localhost:8000/ics/{result['id']}")
    lines.append(f"{result['tokens']} Tokens, EUR {result['cost_eur']:.4f}, {result['seconds']}s")
    if result["consent"]["learn"]:
        lines.append(f"Falsche Angabe? python correct.py {result['id']} --field deadline "
                     "--value 2027-01-15")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("letter", help=".txt, .pdf, .jpg, .png oder .webp")
    parser.add_argument("--harness", default="v0")
    parser.add_argument("--lang", choices=["en", "de"], default=CONFIG["explanation_language"])
    parser.add_argument("--no-memory", action="store_true", help="frühere Korrekturen ignorieren")
    parser.add_argument("--send", action="store_true", help="Brief zur Analyse an das Modell senden")
    parser.add_argument("--store", action="store_true", help="geschwärzte Auswertung speichern")
    parser.add_argument("--learn", action="store_true",
                        help="aus Korrekturen lernen (nur mit --store)")
    parser.add_argument("--db", default=None, help="Pfad zur Datenbank (Standard: data/lotse.db)")
    args = parser.parse_args(argv)

    import core  # inside main: core imports pipeline (no circular import at load time)
    if not args.send:
        print(f"{core.SEND_REQUIRED_MESSAGE} Mit --send senden.")
        raise SystemExit(2)

    lotse = core.Lotse.open(args.db, LLM(), args.harness)
    try:
        result = lotse.start_letter(args.letter, send=True, store=args.store, learn=args.learn,
                                    lang=args.lang, use_memory=not args.no_memory)
    finally:
        lotse.close()
    print(format_card(result))


if __name__ == "__main__":
    main()
