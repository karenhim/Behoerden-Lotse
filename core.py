"""The shared core: every feature lives here; web app and later front ends only call it.

core.py is the only module that opens write transactions (db.tx). The model call
(pipeline.analyze) always happens before a transaction is opened, never inside one.
"""
import json
import time
import uuid

import db
from harness import load_harness
from memory import Memory
import pipeline

SEND_REQUIRED_MESSAGE = "Ohne Senden kann der Lotse den Brief nicht lesen."


class CoreError(Exception):
    """Base class for errors the web layer may show to the user."""

    def __init__(self, message=""):
        super().__init__(message)
        self.message = message


class ConsentError(CoreError):
    def __init__(self, which, message):
        super().__init__(message)
        self.which = which


class NotFound(CoreError):
    pass


def normalize_consent(send=False, store=False, learn=False):
    """Missing consent counts as refused (D-01); learning needs storing (D-23)."""
    if not send:
        raise ConsentError("send", SEND_REQUIRED_MESSAGE)
    return {"send": True, "store": bool(store), "learn": bool(store) and bool(learn)}


class Lotse:
    def __init__(self, conn, llm, harness_version="v0"):
        self.conn = conn
        self.llm = llm
        self.harness_version = harness_version
        self.memory = Memory(conn)

    @classmethod
    def open(cls, path=None, llm=None, harness_version="v0"):
        return cls(db.connect(path or db.DB_PATH), llm, harness_version)

    def start_letter(self, path, *, send=False, store=False, learn=False, lang="de",
                     use_memory=True):
        consent = normalize_consent(send, store, learn)
        harness = load_harness(self.harness_version)
        harness.use_memory = use_memory
        result = pipeline.analyze(path, harness, self.llm, self.memory, lang)  # no open tx here

        keep = consent["store"]  # without storing, the row carries no content (D-26)
        with db.tx(self.conn):
            self.conn.execute(
                "INSERT INTO letter (id, created_at, harness_version, consent_send,"
                " consent_store, consent_learn, consent_at, letter_type, masked_text, pred_json,"
                " conf_json, explanation_text, explanation_label, examples_json, over_token_cap,"
                " tokens, cost_eur, seconds)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (result["id"], result["created_at"], result["harness_version"],
                 1, int(consent["store"]), int(consent["learn"]),
                 time.strftime("%Y-%m-%dT%H:%M:%S"),
                 result["letter_type"] if keep else None,
                 result["masked_text"] if keep else None,
                 _dumps(result["prediction"]) if keep else None,
                 _dumps(result["confidence"]) if keep else None,
                 result["explanation"]["text"] if keep else None,
                 result["explanation"]["label"],
                 _dumps(result["examples_used"]) if keep else None,
                 int(bool(result["over_token_cap"])), result["tokens"], result["cost_eur"],
                 result["seconds"]))
        result["consent"] = consent
        result["saved"] = consent["store"]
        result["memory_size"] = self.memory.count()
        return result

    def close(self):
        self.conn.close()


def _dumps(value):
    return json.dumps(value, ensure_ascii=False)
