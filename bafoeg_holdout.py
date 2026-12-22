"""Erkennung reservierter BAföG-Testbriefe anhand des geschwärzten Volltexts."""

import hashlib
import json
import unicodedata
from pathlib import Path


MANIFEST = Path(__file__).resolve().parent / "gold" / "bafoeg" / "split.json"


def text_fingerprint(masked_text: str) -> str:
    """SHA-256 nach NFC- und Leerraum-Normalisierung gemäß Split-Version 1."""
    normalized = " ".join(unicodedata.normalize("NFC", masked_text).split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def is_holdout(masked_text: str) -> bool:
    """Prüft den Inhalt unabhängig von Dateiname und Upload-ID."""
    split = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if split["version"] != 1:
        raise ValueError("Unbekannte BAföG-Split-Version")
    candidate = text_fingerprint(masked_text)
    return any(
        entry["fingerprint"] == candidate
        for entry in split["letters"] if entry["subset"] == "holdout"
    )
