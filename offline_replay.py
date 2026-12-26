"""Offline-Adapter: gespeicherte Modellantworten für die mitgelieferten Demonstrationsbriefe.

`python app.py --offline` setzt `ReplayLLM` an die Stelle des Claude-Adapters (`llm.LLM`). Er
hat dieselbe Aufrufform und beantwortet genau die Zwecke, die die Pipeline stellt: `ocr`,
`extraction` und `explainer`. Die Antworten stehen in `demo/bafoeg/responses.json`, die
Quellbriefe in `demo/bafoeg/briefe/`. Beides liegt im Git-Stand und ist unabhängig von
den Testfällen und ihren Sollwerten.

Gewählt wird nach dem SHA-256 des **vollständigen** geschwärzten Brieftexts, nicht nach dem
Briefanfang: Die Briefköpfe der Demobriefe sind gleich und dürfen nicht kollidieren. Eine
binäre Transkription (Foto, Scan) findet ihre Antwort über den SHA-256 des gesendeten
Bildblocks, hinterlegt als Fixture-Kennung im Abschnitt `ocr`. Alles Unbekannte endet mit
`OfflineAnswerMissing`. Es gibt keinen Online-Fallback und keinen Netzzugriff.
"""
import copy
import hashlib
import json
from pathlib import Path

from llm import Reply

HERE = Path(__file__).resolve().parent
DEMO_DIR = HERE / "demo" / "bafoeg" / "briefe"
RESPONSES_PATH = HERE / "demo" / "bafoeg" / "responses.json"
LETTER_MARK = "## Letter\n"
MISSING_MESSAGE = ("Im Offline-Modus gibt es nur gespeicherte Antworten für die mitgelieferten "
                   "Demonstrationsbriefe. Für diesen Brief gibt es keine. Wähle einen "
                   "Beispielbrief oder starte die App ohne --offline mit eigenem Zugang.")


class OfflineAnswerMissing(Exception):
    """No stored answer for this input; the message is meant for the person at the screen."""


def text_key(masked_text):
    """SHA-256 of the complete masked text."""
    return hashlib.sha256(masked_text.encode("utf-8")).hexdigest()


def block_key(block):
    """SHA-256 of the data of the image or document block that was sent for transcription."""
    return hashlib.sha256(block["source"]["data"].encode("ascii")).hexdigest()


def _usage(purpose):
    return {"purpose": purpose, "model": "offline-replay", "input_tokens": 0,
            "output_tokens": 0, "cost_eur": 0.0}


class ReplayLLM:
    """Same call shape as llm.LLM, answers only from the stored responses."""

    def __init__(self, path=None):
        registry = json.loads(Path(path or RESPONSES_PATH).read_text(encoding="utf-8"))
        if registry.get("version") != 1:
            raise ValueError("Unbekannte Version der gespeicherten Antworten.")
        self.letters, self.transcripts = {}, {}
        for entry in registry["letters"]:
            if entry["text_sha256"] in self.letters:
                raise ValueError(f"Zwei Antworten für denselben Brieftext (doppelt): {entry['file']}")
            self.letters[entry["text_sha256"]] = entry
        for entry in registry.get("ocr", []):
            if entry["block_sha256"] in self.transcripts:
                raise ValueError(f"Zwei Transkriptionen für dasselbe Bild (doppelt): "
                                 f"{entry['fixture_id']}")
            self.transcripts[entry["block_sha256"]] = entry
        self.calls = []

    def demo_files(self):
        """Names of the registered letter files that exist, sorted."""
        return sorted(e["file"] for e in self.letters.values() if (DEMO_DIR / e["file"]).is_file())

    def _letter_entry(self, content):
        """The entry whose complete text ends the prompt after some `## Letter` marker."""
        start = content.find(LETTER_MARK)
        while start >= 0:
            entry = self.letters.get(text_key(content[start + len(LETTER_MARK):]))
            if entry:
                return entry
            start = content.find(LETTER_MARK, start + 1)
        raise OfflineAnswerMissing(MISSING_MESSAGE)

    def __call__(self, *, model=None, messages, purpose="", **kwargs):
        self.calls.append(purpose)
        content = messages[0]["content"]
        if purpose == "ocr":
            block = next((b for b in content if isinstance(b, dict) and "source" in b), None)
            entry = self.transcripts.get(block_key(block)) if block else None
            if entry is None:
                raise OfflineAnswerMissing(MISSING_MESSAGE)
            return Reply(text=entry["transcript"], usage=_usage(purpose))
        if purpose == "extraction":
            entry = self._letter_entry(content)
            return Reply(text="", data=copy.deepcopy(entry["extraction"]), usage=_usage(purpose))
        if purpose == "explainer":
            entry = self._letter_entry(content)
            language = "en" if "simple English" in content else "de"
            return Reply(text=entry["explanation"][language], usage=_usage(purpose))
        raise OfflineAnswerMissing(MISSING_MESSAGE)  # judge, reflection: nothing stored

    def count_tokens(self, **kwargs):
        return 1000  # the stored letters are far below the token cap
