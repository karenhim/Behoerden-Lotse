import hashlib
import json
import unicodedata
from pathlib import Path

import pytest

from privacy import mask


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "gold" / "bafoeg"
DEVELOPMENT = {"DEMO-27-A", "DEMO-27-B", "BE-C", "BE-D"}
HOLDOUT = {"BE-E", "BE-F"}


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def fingerprint(text):
    return digest(" ".join(unicodedata.normalize("NFC", text).split()))


def records():
    assert (DATA / "letters.jsonl").is_file(), "Eingefrorener Berliner Bestand fehlt"
    return [json.loads(line) for line in (DATA / "letters.jsonl").read_text("utf-8").splitlines()]


def manifest():
    return json.loads((DATA / "split.json").read_text("utf-8"))


def check_freeze(rows, split):
    assert split["version"] == 1
    entries = {item["id"]: item for item in split["letters"]}
    assert 8 <= len(entries) == len(split["letters"]) == len(rows) <= 12
    assert set(entries) == {row["id"] for row in rows}
    assert {row["case_id"] for row in rows} == DEVELOPMENT | HOLDOUT
    assert len({fingerprint(row["text"]) for row in rows}) == len(rows)
    for row in rows:
        entry = entries[row["id"]]
        assert row["case_id"] == entry["case_id"]
        expected = "holdout" if row["case_id"] in HOLDOUT else "development"
        assert entry["subset"] == expected
        assert row["text"] == mask(row["text"])
        assert digest(row["text"]) == entry["text_sha256"]
        assert fingerprint(row["text"]) == entry["fingerprint"]
        label = json.dumps(row["gold"], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        assert digest(label) == entry["label_sha256"]
        gold = row["gold"]
        for field in ("letter_type", "date", "authority", "goal"):
            assert gold[field]
        for task in gold["tasks"]:
            assert task["action"] and task["quote"] and task["quote"] in row["text"]
        if gold["deadline"]:
            assert gold["deadline"]["quote"] in row["text"]
            assert gold["deadline"]["date"]
    assert any(not row["gold"]["tasks"] and row["gold"]["deadline"] is None for row in rows)


def test_frozen_corpus(isolated):
    rows = records()
    check_freeze(rows, manifest())
    for path in (ROOT / "testfaelle" / "bafoeg").glob("*/*-brief.txt"):
        public = path.read_text("utf-8").strip()
        assert any(row["text"] == public and row["case_id"] in DEVELOPMENT for row in rows)


@pytest.mark.parametrize("change", ["duplicate", "text", "label", "subset"])
def test_freeze_detects_changes(change, isolated):
    rows, split = records(), manifest()
    if change == "duplicate":
        rows[1]["id"] = rows[0]["id"]
    elif change == "text":
        rows[0]["text"] += " Zusatz."
    elif change == "label":
        rows[0]["gold"]["goal"] = "Geändert"
    else:
        split["letters"][0]["subset"] = "holdout"
    with pytest.raises(AssertionError):
        check_freeze(rows, split)


def test_upload_identity_uses_only_complete_text_and_manifest(isolated, monkeypatch):
    from importlib.util import find_spec

    assert find_spec("bafoeg_holdout"), "Produktfilter für reservierte Uploads fehlt"
    import bafoeg_holdout

    rows = {r["id"]: r["text"] for r in records()}
    renamed = isolated / "neuer-upload-447.txt"
    renamed.write_text(unicodedata.normalize("NFD", rows["E1"]).replace(" ", "\t"), "utf-8")
    uploaded_text = renamed.read_text("utf-8")
    read_text = Path.read_text

    def only_manifest(path, *args, **kwargs):
        assert path == DATA / "split.json", f"Unerwartete Datenquelle: {path}"
        return read_text(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", only_manifest)
    assert bafoeg_holdout.is_holdout(uploaded_text)
    assert bafoeg_holdout.is_holdout(rows["E1-T"])
    assert rows["D1"][:40] == rows["E1"][:40]
    assert not bafoeg_holdout.is_holdout(rows["D1"])
    assert not bafoeg_holdout.is_holdout(rows["E1"] + " Weitere Unterlage.")
