import hashlib
import json
from datetime import date
from pathlib import Path


DATA = Path(__file__).resolve().parents[1] / "resources" / "bafoeg"


def _read(folder, name):
    return json.loads((folder / name).read_text(encoding="utf-8"))


def pending_review(folder):
    sources = _read(folder, "source_excerpts.json")
    steps = []
    for step in _read(folder, "milestones.json"):
        content = [step, sources[step["source_id"]]]
        encoded = json.dumps(content, sort_keys=True, ensure_ascii=False).encode("utf-8")
        steps.append(dict(id=step["id"], sha256=hashlib.sha256(encoded).hexdigest(),
                          result="pending", question=None))
    return dict(status="pending", reviewer=None, reviewed_on=None, steps=steps)


def validate_review(folder, *, require_approval=False):
    review = _read(folder, "review.json")
    expected = pending_review(folder)["steps"]
    rows = review["steps"]
    assert [row["id"] for row in rows] == [step["id"] for step in expected]
    for row, step in zip(rows, expected, strict=True):
        assert row["sha256"] == step["sha256"], f'{row["id"]}: Inhalt geändert'
        assert row["result"] in {"pending", "approved", "changes_requested"}
    assert review["status"] in {"pending", "approved"}
    if require_approval or review["status"] == "approved":
        assert review["status"] == "approved", "Fachliche Zweitprüfung ausstehend"
        assert isinstance(review["reviewer"], str) and review["reviewer"].strip()
        assert date.fromisoformat(review["reviewed_on"]) <= date.today()
        assert all(row["result"] == "approved" and not row["question"] for row in rows)


def test_actual_approval():
    validate_review(DATA, require_approval=True)
